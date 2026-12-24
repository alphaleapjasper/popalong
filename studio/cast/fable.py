"""Heroes of the old stories. Many are the same animal in different moods, so each is made by one helper."""
from forest import bunny_head, foxy, mousey, prickly, squirrelly
from growth import bark, blades, bloom, cluster, leafy, leaves, limb, petal, scatter, sprigs, wander
from jungle import _leaf_on
from kinds import *  # noqa: F403
from pelt import Pelt, look, noise, pelt, smooth
from workshop import toy

INNER = hide("#c89484", 0.6)
WOOLLEN = knitted("#9c2c24")
GRAPE = Mat("#4c2c50", rough=0.3, fuzz=0.35)


# --- the hare and the tortoise -------------------------------------------------------------------


HARE_BONES = [
    ("body", ""), ("torso", r"rootJoint|spine_|spine\.00[123]|belly|pelvis"), ("neck", r"spine\.00[45]|Breast"), ("neck.head", r"spine\.006|face"), ("head.earR", r"^Bone(_|\.001)"), ("head.earL", r"^Bone\.00[23]"),
    ("armL", r"(shoulder|upper_arm)\.L"), ("armL.elbowL", r"(forearm|hand|f_toe)\.L"), ("armR", r"(shoulder|upper_arm)\.R"), ("armR.elbowR", r"(forearm|hand|f_toe)\.R"),
    ("legL", r"thigh\.L"), ("legL.kneeL", r"(shin|foot|r_toe)\.L"), ("legR", r"thigh\.R"), ("legR.kneeR", r"(shin|foot|r_toe)\.R"), ("tail1", "tail"),
]


def _hare(name: str, found: str, looks: tuple[str, str], yaw: float) -> tuple[Model, Pelt]:
    """A brown hare, after the rabbit by victory_mirosya: amber eyes, and black tips to its ears."""
    m = Model(name, yaw=yaw)
    p = pelt(m, found, HARE_BONES, coat("#8c6a42", 0.022), pivots={"armL": r"upper_arm\.L", "armR": r"upper_arm\.R", "torso": r"spine\.002", "neck": r"spine\.005"})
    p.v = p.v.copy()
    grain = noise(p.v, 26, 3)
    ears = p.pull(r"^Bone")
    under = smooth(_below(p, r"spine\.005", "spine_"), 0.05, 0.75) * (1 - ears)
    back = np.array(Mat("#7c5a34").rgb) * (0.88 + 0.5 * grain)[:, None]
    p.rgb = np.clip(back, 0, 1).astype(F)
    p.tint(smooth(grain, 0.05, 0.35), "#3c2a1a", 0.55).tint(p.pull(r"spine\.00[45]|shoulder|upper_arm"), "#a06c38", 0.5)
    p.tint(under, "#e6dccc", 0.96).tint(p.pull("forearm|hand|f_toe|shin|foot|r_toe"), "#a87c4c", 0.6)
    face = p.pull(r"spine\.006|face")
    nose = p.v[face > 0.5][p.v[face > 0.5][:, 2].argmax()]
    p.tint(np.clip(1 - np.linalg.norm(p.v - nose, axis=1) / 0.11, 0, 1) * (p.v[:, 1] < nose[1] + 0.012), "#e0d2bc", 0.8)
    for x, y, z, r in p.eyes:  # A pale ring round each eye.
        p.tint(smooth(-np.linalg.norm(p.v - vec((x, y, z)), axis=1), -r * 2.4, -r * 1.2), "#d8c09a", 0.75)
    # Ears: pale inside, black at the tips.
    for bone, tip in ((r"^Bone(_|$)", r"^Bone\.001"), (r"^Bone\.002", r"^Bone\.003")):
        a, b = p.at(bone), p.at(tip)
        far = (p.v - a) @ (b - a) / ((b - a) @ (b - a))
        mine = p.pull(bone + "|" + tip)
        p.tint(mine * smooth(far, 1.55, 1.75), "#17110d")
        p.tint(mine * (p.n[:, 2] > 0.3) * (far > 0.15) * (far < 1.7), "#c49a84", 0.8)
    p.long *= (1 - 0.72 * ears) * (1 - 0.5 * face) * (1 - 0.45 * p.pull("hand|f_toe|foot|r_toe|forearm"))
    p.tint(p.pull("tail") * (_below(p, r"spine\.005", "spine_") > -0.1), "#efe8da").tint(p.pull("tail") * (_below(p, r"spine\.005", "spine_") <= -0.1), "#1c1612")
    p.long += p.pull("tail") * 0.02
    p.bare(np.linalg.norm(p.v - nose, axis=1) < 0.014, Mat("#ffffff", rough=0.4, fuzz=0.1, stuff="leather"))
    p.tint(np.linalg.norm(p.v - nose, axis=1) < 0.014, "#7c4c40")
    look(m, p, iris="#b87a24", pupil=30, ring=74, size=1.0, side=72, up=8, deep=0.1, lid=Mat("#7c5c3a", rough=0.7, fuzz=0.2, stuff="skin"), looks=looks)
    hair = Mat("#e8e0d4", rough=0.4, fuzz=0)
    r = np.random.default_rng(5)
    for q in (1, -1):
        for i in range(7):
            a = nose + vec((q * 0.026, -0.006 - 0.005 * (i % 3), -0.03 - 0.005 * i))
            b = a + unit(vec((q, r.uniform(-0.4, 0.3), r.uniform(-0.3, 0.35)))) * r.uniform(0.09, 0.15)
            m.solid("head", hair, rod([a, (a + b) / 2 + vec((0, 0.008, 0)), b], [0.0012, 0.0008, 0.0003], 4, 6))
    m.traits["quad"] = 1
    return m, p


@toy
def hare_ready() -> Model:
    m, _ = _hare("hare-ready", "hare-sit", ("open", "wide"), 34)
    m.pose("b", neck=(-6, 0, 0), head=(-6, 8, 0), armL=(-26, 0, 0), armR=(-14, 0, 0), earL=(-14, 0, 0), earR=(10, 0, 0))
    return m


@toy
def hare_run() -> Model:
    m, _ = _hare("hare-run", "hare-run", ("open", "wide"), 60)
    m.pose("a", body=dict(t=(0, 0.05, 0)))
    m.pose("b", body=dict(r=(-8, 0, 0), t=(0, 0.12, 0)), armL=(30, 0, 0), armR=(22, 0, 0), legL=(-40, 0, 0), legR=(-34, 0, 0), earL=(-12, 0, 0), earR=(-12, 0, 0))
    m.traits["runs"] = 1
    return m


@toy
def hare_nap() -> Model:
    m, _ = _hare("hare-nap", "hare-nap", ("shut", "shut"), 48)
    m.pose("b", torso=dict(s=(1.05, 1.05, 1.0)), head=(3, 0, 4))
    return m


@toy
def hare_late() -> Model:
    m, _ = _hare("hare-late", "hare-sit", ("worry", "worry"), -30)
    m.pose("a", neck=(10, 0, 0), head=(12, 0, -4), earL=(-46, 0, -20), earR=(-40, 0, 20))
    m.pose("b", neck=(4, 0, 0), head=(-6, 0, 4), armL=(-20, 0, 0), armR=(-20, 0, 0), earL=(-60, 0, -14), earR=(-60, 0, 14))
    return m


def _tortoise(name: str, looks: tuple[str, str], yaw: float) -> tuple[Model, Pelt]:
    """A giant tortoise, after the one by dalez92."""
    m = Model(name, yaw=yaw)
    groups = [("body", ""), ("torso", "shell"), ("neck", "neck"), ("neck.head", "head"), ("legFL", "armL"), ("legFR", "armR"), ("legBL", "legL"), ("legBR", "legR")]
    p = pelt(m, "tortoise", groups, Mat("#7c7456", rough=0.7, fuzz=0, stuff="scales"))
    p.grade((2.5, 2.35, 2.0), 0.92)
    shell = p.pull("shell") > 0.6
    p.bare(shell & (p.v[:, 1] > 0.3), Mat("#ffffff", rough=0.46, fuzz=0, stuff="leather"))
    # Every plate is paler in the middle, where the oldest horn is.
    p.tint(shell * smooth(noise(p.v, 5, 3), -0.1, 0.4), "#8a7448", 0.35)
    look(m, p, iris="#241810", white="#1a120c", pupil=44, ring=80, size=1.0, side=62, up=6, lid=Mat("#4c4436", rough=0.6, fuzz=0, stuff="skin"), looks=looks)
    m.traits["quad"] = 1
    return m, p


@toy
def tortoise_ready() -> Model:
    m, _ = _tortoise("tortoise-ready", ("open", "wide"), 40)
    m.pose("b", neck=(-10, 0, 0), head=(-6, 0, 6), legFL=(-16, 0, 0))
    return m


@toy
def tortoise_walk() -> Model:
    m, _ = _tortoise("tortoise-walk", ("open", "soft"), 52)
    m.pose("a", legFL=(-12, 0, 0), legBR=(-10, 0, 0), legFR=(10, 0, 0), legBL=(8, 0, 0))
    m.pose("b", legFL=(12, 0, 0), legBR=(10, 0, 0), legFR=(-14, 0, 0), legBL=(-10, 0, 0), neck=(6, 0, 0))
    m.traits["walks"] = 1
    return m


def trophy(m: Model, bone: str, at: Vec, size: float) -> None:
    profile = [(0, 0), (0.34, 0), (0.34, 0.05), (0.3, 0.08), (0.2, 0.11), (0.1, 0.18), (0.08, 0.26), (0.12, 0.3), (0.08, 0.34), (0.07, 0.42), (0.2, 0.5), (0.33, 0.64), (0.39, 0.82), (0.41, 1.02), (0.44, 1.05), (0.42, 1.07), (0.38, 1.05), (0.35, 0.82), (0.0, 0.62)]
    m.solid(bone, GOLD, lathe([(x * size, y * size) for x, y in profile], 40, 40).moved(at))
    for s in (-1, 1):
        m.solid(bone, GOLD, rod([vec(at) + vec((s * x * size, y * size, 0)) for x, y in ((0.4, 0.95), (0.56, 1.0), (0.66, 0.84), (0.56, 0.68), (0.34, 0.66))], size * 0.035, 9, 18))


@toy
def tortoise_win() -> Model:
    m, _ = _tortoise("tortoise-win", ("open", "soft"), 36)
    cup = m.bone("cup", (0.62, 0, 0.75), "root")
    trophy(m, cup, (0.62, 0.0, 0.75), 0.42)
    m.pose("b", neck=(-14, 0, 0), head=(-8, 0, 6))
    m.traits["glints"] = 1
    return m


@toy
def robin_flag() -> Model:
    back, red, white = plume("#6c5a44", 0.028), plume("#b85420", 0.028), plume("#ddd4c4", 0.028)
    b = bird("robin-flag", back, body=(0.155, 0.165, 0.19), body_at=(0, 0.35, 0), lean=36, breast=red, neck=(0.12, 0.105), head_at=(0, 0.6, 0.1), skull=0.112, wing=(quill("#5c4a34"), quill("#4c3c2a")), wing_long=0.34, legs=Mat("#7c5a3c", rough=0.6, fuzz=0, stuff="scales"), leg_r=0.0095, toe=0.075, thigh=white, cover=back)
    m, c = b.m, b.c
    c.patch(lambda p: p[:, 1] - 0.29 - 0.02 * noise(p, 14, 3) + 0.4 * np.clip(p[:, 2], -1, 0) + 0.1 * np.clip(-p[:, 2], 0, 1), white, on="torso")
    c.patch(lambda p: d_ball(p, (0, 0.565, 0.2), (0.105, 0.1, 0.12)) + 0.008 * noise(p, 26, 3), red, on=("head", "torso"))
    beak(b, 0.055, 0.0145, 0.016, horn("#3c3024", 0.36), y=-0.012, hook=0.3, open_=24)
    t = m.bone("tail1", (0, 0.29, -0.18), "body")
    u = np.linspace(-1, 1, 9)
    feathers(m, t, np.stack([(q * 0.032, 0.28, -0.16) for q in u]), np.stack([(q * 0.2, 0.1, -1) for q in u]), np.full(9, 0.22), 0.021, [quill("#5c4a34")], np.tile(vec((0, 1, 0.1)), (9, 1)), 0.0)
    eyes(b, 0.031, 0.018, 0.0205, side=58, iris="#140e0a", white="#140e0a", pupil=40, ring=80, lid=hide("#6c5a44", 0.6), look=("open", "wide"))
    flag = m.bone("flag", (-0.2, 0.4, 0.05), "wingR")
    m.solid(flag, timber("#a07848"), rod([(-0.235, 0.05, 0.1), (-0.235, 0.82, 0.1)], 0.0085, 9, 1))
    n, k = 25, 13
    u, t_ = np.meshgrid(np.linspace(0, 1, n), np.linspace(0, 1, k), indexing="ij")
    x, y = -0.245 - 0.3 * u, 0.8 - 0.21 * t_ - 0.03 * u
    z = 0.1 + 0.026 * np.sin(u * 7) * u**0.6
    v = np.stack([x, y, z], axis=-1).reshape(-1, 3)
    f = np.array([q for a in range(n - 1) for b_ in range(k - 1) for q in ((a * k + b_, (a + 1) * k + b_, a * k + b_ + 1), (a * k + b_ + 1, (a + 1) * k + b_, (a + 1) * k + b_ + 1))])
    who = np.array([(a // 6 + b_ // 4) % 2 for a in range(n - 1) for b_ in range(k - 1) for _ in (0, 1)])
    normal = unit(np.stack([0.18 * np.cos(u * 7), np.zeros_like(u), np.ones_like(u)], axis=-1).reshape(-1, 3)).astype(F)
    m.solid(flag, fabric("#a42c24"), Solid(v.astype(F), normal, f[who == 1]))
    m.solid(flag, fabric("#e4dccb"), Solid(v.astype(F), normal, f[who == 0]))
    m.pose("b", wingL=(0, 0, 80), wingR=(0, 0, -88), flag=(0, 0, 88), head=(-12, 0, 0))
    return m


@toy
def hedgehog_cheer() -> Model:
    b = prickly("hedgehog-cheer", True, ("open", "wide"))
    m = b.m
    r = np.random.default_rng(4)
    for s, t in LR:  # Pompoms made of paper streamers.
        at = vec((s * 0.168, 0.3, 0.06))
        n = 150
        way = unit(r.normal(size=(n, 3)))
        for i, hexed in enumerate(("#d8a028", "#e8c050")):
            m.solid(f"arm{t}", Mat(hexed, rough=0.45, fuzz=0, stuff="paper"), leaves(np.tile(at, (n // 2, 1)).astype(F), way[i::2], 0.115, 5 + i, "long", way[i::2], 0.3, wide=0.8))
    m.pose("b", armL=(0, 0, 88), armR=(0, 0, -88), head=(-8, 0, -5), legL=(0, 0, 10), legR=(0, 0, -10))
    return m


@toy
def ladybird() -> Model:
    """After the ladybird by suttonj94."""
    m = Model("ladybird", yaw=34)
    p = pelt(m, "ladybird", [("body", ""), ("torso", "case"), ("head", "front"), ("wingL", "left"), ("wingR", "right")], Mat("#ffffff", rough=0.16, fuzz=0, stuff="plain"), bones={"case": (0, 0.4, 0), "front": (0, 0.5, 0.45), "left": (0.05, 0.86, 0.2), "right": (-0.05, 0.86, 0.2)})
    # The red cases over its wings, down to the edge where they meet the body.
    shell = (p.v[:, 2] < 0.2) & (p.v[:, 1] > 0.33 + 0.12 * np.clip(-p.v[:, 2] - 0.6, 0, 1)) & (np.abs(p.v[:, 0]) < 0.66)
    p.belong("case", ~shell).belong("front", ~shell & (p.v[:, 2] > 0.42) & (np.abs(p.v[:, 0]) < 0.36)).belong("left", shell & (p.v[:, 0] >= 0)).belong("right", shell & (p.v[:, 0] < 0))
    p.grade((1.0, 0.84, 0.72), 1.25)
    for s, t in LR:
        under = m.bone(f"fly{t}", (s * 0.08, 0.7, 0.1), "body")
        _membrane(m, under, (s * 0.08, 0.7, 0.1), s, 1.0, 0.36, -0.35)
        m.only("b", under)
        m.pose("b", **{f"wing{t}": (0, s * -52, s * 26)})
    m.traits["flutters"] = 12
    return m


def _membrane(m: Model, bone: str, at: Vec, s: int, long: float, wide: float, back: float, up: float = 0.0) -> None:
    """An insect's wing: clear as glass, with dark veins."""
    d = unit(vec((s, up, back)))
    side = unit(vec((s * back * -1 * 0.0 + (-back) * s * 0.0, 0, 0)) + np.cross(d, UP) * -s)
    n = 18
    t = np.linspace(0, 1, n)
    top = wide * 0.34 * np.sin(np.clip(t * 0.96 + 0.02, 0, 1) * np.pi) ** 0.6
    low = -wide * 0.66 * np.sin(np.clip(t * 0.96 + 0.02, 0, 1) ** 1.3 * np.pi) ** 0.7
    p = vec(at) + d * (t * long)[:, None]
    a, b = p + side * top[:, None], p + side * low[:, None]
    v = np.concatenate([a, b]).astype(F)
    f = np.array([q for i in range(n - 1) for q in ((i, i + n, i + 1), (i + 1, i + n, i + n + 1))])
    m.solid(bone, Mat("#d8dcd4", rough=0.06, metal=0.1, fuzz=0, stuff="leaf"), Solid(v, np.tile(unit(np.cross(d, side) * s), (2 * n, 1)).astype(F), f))
    vein = Mat("#4c3a24", rough=0.5, fuzz=0)
    for u in (1.0, 0.45, -0.1, -0.55, -1.0):
        line = p + side * (np.where(u > 0, top * u, -low * u))[:, None]
        m.solid(bone, vein, rod([tuple(q) for q in line[::3]], 0.0022, 4, 10))
    for i in range(3, n - 2, 4):
        m.solid(bone, vein, rod([tuple(p[i] + side * top[i]), tuple(p[i + 1] + side * low[i + 1])], 0.0016, 4, 2))


@toy
def mole() -> Model:
    m = Model("mole", yaw=14)
    velvet, pink = coat("#2e2826", 0.022), hide("#c08c80", 0.45)
    body = m.bone("body", (0, 0.1, 0))
    torso = m.bone("torso", (0, 0.1, 0), body)
    m.bone("head", (0, 0.44, 0), body)
    c = m.clay(k=0.06, detail=120, tris=5200)
    b = Build(m, c)
    c.limb(torso, (0, 0.02, 0), (0, 0.42, 0), 0.19, 0.165, velvet)
    head(b, (0, 0.52, 0.03), 14, (0.13, 0.12, 0.125), (0.24, 0.028, 0.06, 0.021), velvet, wide=1.05, cheek=0.05, neck=((0, 0.4, 0), 0.16, 0.12), k=0.05)
    c.patch(lambda p: d_ball(p, tuple(b.on_head(0, -0.03, 0.235)), (0.032, 0.026, 0.04)), pink, on="head")
    c.trim(tuple(b.on_head(0, -0.03, 0.22)), 0.03, 0.1, 0.03)
    nosepad(b, (0, -0.026, 0), (0.0205, 0.015, 0.014), PINK_NOSE)
    jaw(b, (0, -0.066, 0.05), (0, -0.056, 0.165), (0.034, 0.013), velvet, open_=17, tongue=0.5)
    whiskers(b, (0.03, -0.04, 0.18), 0.075, count=5)
    glass = Mat("#1c1a18", rough=0.24, metal=0.5, fuzz=0)
    for s, t in LR:
        a = m.bone(f"arm{t}", (s * 0.14, 0.32, 0.06), body)
        c.limb(a, (s * 0.14, 0.33, 0.06), (s * 0.23, 0.27, 0.12), 0.05, 0.044, velvet, k=0.02)
        # Hands like garden forks, turned outwards.
        hand = m.clay(k=0.008, detail=60, tris=900, joint=0.006)
        hand.ball(a, (s * 0.275, 0.255, 0.15), (0.05, 0.046, 0.021), pink, (0, s * 24, 0))
        for i in range(5):
            w = math.radians((i - 2) * 23)
            root = vec((s * 0.275, 0.255, 0.155)) + vec((s * math.cos(w) * 0.042, math.sin(w) * 0.042, 0.004))
            tip = root + vec((s * math.cos(w) * 0.034, math.sin(w) * 0.034, 0.008))
            hand.limb(a, tuple(root), tuple(tip), 0.013, 0.0095, pink)
            m.solid(a, horn("#d8c8a8", 0.4), rod([tip, tip + vec((s * math.cos(w) * 0.03, math.sin(w) * 0.03, 0.007))], [0.0085, 0.002], 7, 4))
        eye = b.on_head(s * 0.055, 0.03, 0.128)
        c.trim(tuple(eye), 0.058, 0.1, 0.02)
        m.solid("head", glass, ring(0.036, 0.0036, 32, 8, "z").moved(eye, b.tilt @ turn((0, s * 18, 0))))
        m.solid("head", glass, rod([eye + vec((s * 0.034, 0.002, -0.01)), b.on_head(s * 0.125, 0.036, 0.0)], 0.0026, 6, 3))
    m.solid("head", glass, rod([b.on_head(-0.02, 0.034, 0.128), b.on_head(0, 0.042, 0.136), b.on_head(0.02, 0.034, 0.128)], 0.003, 6, 6))
    eyes(b, 0.055, 0.03, 0.0125, side=16, iris="#140e0a", white="#140e0a", pupil=40, ring=80, lid=hide("#3c3430", 0.6), look=("open", "wide"), out=0.6)
    hill = mound(m, MUD, 0.42, 0.18)
    hill.ring("root", (0, 0.13, 0), 0.215, 0.055, MUD, k=0.05)
    m.comb(torso, (0, -1, 0))
    m.pose("a", body=dict(t=(0, -0.2, 0)), armL=dict(r=(0, 0, 20)), armR=dict(r=(0, 0, -20)))
    m.pose("b", armL=(0, 0, 70), armR=(0, 0, -70), head=(-8, 0, 6))
    return m


@toy
def party_balloons() -> Model:
    m = Model("party-balloons", yaw=0)
    body = m.bone("body", (0, 0.12, 0))
    m.traits["floats"] = 1
    hues = ("#b42820", "#d09820", "#2c6c98", "#4c8438", "#74449c")
    places = ((-0.36, 0.62, 0.0), (-0.19, 0.78, 0.07), (0.0, 0.88, -0.02), (0.19, 0.78, 0.07), (0.36, 0.62, 0.0))
    for i, (hexed, (x, y, z)) in enumerate(zip(hues, places)):
        rubber = Mat(hexed, rough=0.07, fuzz=0)
        b = m.bone(f"arm{i}", (x * 0.1, 0.1, 0), "body")
        s = lathe([(0.118 * math.sin(math.pi * t) ** 0.62 * (0.72 + 0.34 * t) + 0.0, -0.155 + 0.29 * t) for t in np.linspace(0.004, 0.996, 34)], 44, 80)
        s.tone = np.repeat((1.25 - 0.4 * np.abs(s.n[:, 2:3])), 3, axis=1).astype(F)
        m.solid(b, rubber, s.moved((x, y, z), (0, 0, -x * 18)), lathe([(0.008, 0.012), (0.0055, 0.0), (0.0135, -0.013), (0.011, -0.014), (0, -0.004)], 14, 40).moved((x - 0.05 * x, y - 0.155, z)))
        m.solid(b, Mat("#d8d0bc", rough=0.7, fuzz=0), rod([(x * 0.95, y - 0.16, z), (x * 0.4, 0.34, z * 0.5), (0, 0.1, 0)], 0.0017, 5, 14))
        m.pose("b", **{f"arm{i}": dict(r=(0, 0, -x * 30), t=(0, 0.02 * (i % 2), 0))})
    satin = Mat("#b42820", rough=0.3, fuzz=0, stuff="cloth")
    for s in (-1, 1):
        m.solid(body, satin, ring(0.036, 0.009, 24, 8, "z").moved((s * 0.036, 0.107, 0.008), (0, s * 24, s * 20), (1, 0.55, 1.4)), rod([(0, 0.1, 0.012), (s * 0.03, 0.05, 0.02), (s * 0.045, 0.0, 0.012)], [0.007, 0.0095, 0.008], 8, 8))
    m.solid(body, satin, sphere((0.0135, 0.0135, 0.011), 12).moved((0, 0.1, 0.018)))
    return m


# --- the fox and the grapes ----------------------------------------------------------------------


def _vest_fox(name: str, look: tuple[str, str], open_: float = 22, shut: float = 0) -> Build:
    """A fox on his hind legs, in a waistcoat."""
    red, dark, white, green = coat("#b8561e", 0.032), coat("#2a1c18", 0.018), coat("#e8dcc6", 0.032), fabric("#3c5a38")
    b = upright(name, red, head_y=0.76, plump=0.9, shoulders=0.086, arm_r=(0.031, 0.021), leg_r=(0.05, 0.024), hand=dark, foot=dark, size=0.032, foot_size=0.034)
    m = b.m
    foxy(b, red, dark, white, look, open_, shut, neck=((0, 0.6, 0.0), 0.066, 0.056), at=(0, 0.775, 0.03), down=4)
    b.c.patch(lambda p: d_ball(p, (0, 0.6, 0.09), (0.045, 0.14, 0.07)), white, on="torso")
    # The waistcoat is cut open at the front, and buttoned at the waist.
    v = m.clay(k=0.02, detail=110, tris=4200, joint=0.012)
    v.limb("torso", (0, 0.41, 0.0), (0, 0.575, 0.0), 0.113, 0.1, green, k=0.03)
    v.ball("torso", (0, 0.6, 0.0), (0.108, 0.052, 0.088), green)
    v._add([("torso", green, lambda p: np.maximum(np.maximum(b.c.distance(p) - 0.009, p[:, 1] - 0.632), np.abs(p[:, 0]) - 0.098))], None, vec((-0.13, 0.38, -0.13)), vec((0.13, 0.65, 0.13)))
    v.weather(0.0045, 13, 3, 3, True)
    v.cut(lambda p: np.maximum(np.abs(p[:, 0]) - 0.012 - 0.3 * np.clip(p[:, 1] - 0.45, 0, 1), -p[:, 2]), 0.004)
    v.cut(lambda p: p[:, 1] - 0.395 + 0.24 * np.clip(p[:, 2] - 0.05, 0, 1) - 0.0 * p[:, 0], 0.004)
    v.cut(lambda p: d_limb(p, (-0.3, 0.6, 0.0), (0.3, 0.6, 0.0), 0.04, 0.04) + np.where(np.abs(p[:, 0]) < 0.07, 1, 0), 0.004)
    b.c.mow(lambda p: v.distance(p) - 0.006, 0.0, 0.016)
    for y in (0.415, 0.445, 0.475):
        p, n = v.hit((0.022 + 0.28 * max(0, y - 0.45), y, 1), (0, 0, -1))
        m.solid("torso", BRASS, sphere((0.0066, 0.0066, 0.0034), 12).moved(p + n * 0.001, facing(n)))
    brush = coat("#b8561e", 0.075)
    tail(b, [(0, 0.38, -0.09), (0.05, 0.26, -0.22), (0.13, 0.2, -0.36), (0.18, 0.28, -0.46)], [0.026, 0.05, 0.056, 0.02], [brush] * 3 + [coat("#e8dcc6", 0.075)])
    return b


def tin_star(m: Model, bone: str, at: Vec, r: float, mat: Mat, rot: Vec = (0, 0, 0)) -> None:
    c = m.clay(k=0.002, detail=44, tris=320, joint=0.01)
    c.slab(bone, at, star(5, r, r * 0.44), r * 0.05, mat, rot, soft=r * 0.04, puff=0.12)


@toy
def grape_bunch() -> Model:
    m = Model("grape-bunch", yaw=0)
    top = m.bone("body", (0, 0.95, 0))
    m.bone("torso", (0, 0.8, 0), top)
    r = np.random.default_rng(8)
    base = sphere(1, 16)
    n = 66
    for i in range(n):
        u = (i + 0.5) / n
        wide = 0.19 * math.sin(math.pi * min(1, 0.26 + 0.7 * u)) ** 0.8 + 0.008
        a, q = i * 2.39996, wide * (0.72 + 0.28 * r.random())
        big = r.uniform(0.05, 0.061)
        s = base.moved((math.sin(a) * q, 0.76 - 0.68 * u, math.cos(a) * q * 0.9), None, (big, big * 1.12, big))
        shade = np.array(Mat("#4c2454").rgb) * r.uniform(0.7, 1.35)
        haze = np.clip(0.3 + 0.8 * noise(s.v, 13, i % 9, 2), 0, 1)[:, None] * 0.34
        s.tone = (shade * (1 - haze) + np.array(Mat("#8c7ca8").rgb) * haze).astype(F)
        m.solid("torso", Mat("#ffffff", rough=0.26, fuzz=0.35), s)
    wood = bark("#6c5a44", along="x")
    m.solid(top, wood, limb(wander((-0.36, 0.95, 0), (0.38, 0.94, 0), 12, 0.03, 4), 0.02, 0.013, 9, lumps=0.2))
    m.solid(top, leafy("#64803a"), limb(curve([(0, 0.95, 0.0), (0.01, 0.86, 0.01), (0, 0.72, 0)], 6), 0.01, 0.008, 7))
    for x, way, long in ((-0.17, (-0.5, -0.35, 0.8), 0.24), (0.15, (0.55, -0.3, 0.75), 0.25), (0.03, (0.1, 0.45, 0.8), 0.18), (-0.3, (-0.8, 0.2, 0.4), 0.17), (0.32, (0.8, 0.25, 0.4), 0.17)):
        _leaf_on(m, top, (x, 0.94, 0.01), way, long, long * 0.44, leafy(("#4c7030", "#62803a")[x > 0]), 0.3)
    m.solid(top, leafy("#64803a"), rod([(0.2, 0.95, 0), (0.24, 0.86, 0.06), (0.2, 0.82, 0.09), (0.23, 0.78, 0.09), (0.26, 0.81, 0.08), (0.23, 0.83, 0.07)], [0.005, 0.0018], 6, 22))
    m.pose("b", torso=(0, 0, 9), body=(0, 0, -5))
    return m


@toy
def bee() -> Model:
    m = Model("bee", yaw=48)
    body = m.bone("body", (0, 0.42, 0))
    m.bone("torso", (0, 0.42, 0), body)
    m.bone("head", (0, 0.42, 0.2), body)
    amber, black, fluff = Mat("#b8781c", rough=0.3, fuzz=0.1, hair=0.016, stuff="leather"), Mat("#1c1410", rough=0.3, fuzz=0.1, hair=0.012, stuff="leather"), wool("#c49438", 0.062)
    c = m.clay(k=0.02, detail=120, tris=5200)
    c.ball("torso", (0, 0.44, 0.06), (0.165, 0.16, 0.155), fluff)
    for i, (z, r) in enumerate(((-0.13, 0.15), (-0.2, 0.17), (-0.27, 0.165), (-0.34, 0.14), (-0.41, 0.1), (-0.46, 0.055))):
        c.ball("torso", (0, 0.41 - 0.014 * i, z), (r, r * 0.92, 0.058), amber if i % 2 == 0 else black, (-6, 0, 0), k=0.014)
    c.ball("head", (0, 0.41, 0.24), (0.105, 0.1, 0.07), Mat("#1c1410", rough=0.5, fuzz=0.3, hair=0.024, stuff="leather"), k=0.012)
    for s, t in LR:
        w = m.bone(f"wing{t}", (s * 0.07, 0.56, 0.04), body)
        _membrane(m, w, (s * 0.07, 0.565, 0.04), s, 0.42, 0.15, -0.75, 0.5)
        _membrane(m, w, (s * 0.07, 0.55, 0.0), s, 0.28, 0.12, -1.0, 0.3)
        m.solid("head", Mat("#140e0a", rough=0.12, fuzz=0, stuff="scales"), sphere((0.036, 0.062, 0.046), 22).moved((s * 0.084, 0.425, 0.255), (0, s * 20, s * -12)))
        m.solid("head", GLINT, sphere(0.005, 6).moved((s * 0.09 - 0.01, 0.46, 0.293)))
        m.solid("head", black, rod([(s * 0.025, 0.43, 0.3), (s * 0.05, 0.5, 0.36), (s * 0.1, 0.49, 0.43)], [0.0085, 0.0075, 0.0085], 8, 10))
        for i in range(3):
            x, z = s * 0.08, 0.12 - i * 0.08
            fat = 0.012 + 0.008 * (i == 2)
            m.solid(body, black, rod([(x, 0.32, z), (x + s * 0.09, 0.25, z - 0.01 - 0.03 * i), (x + s * 0.09, 0.13, z - 0.03 - 0.05 * i), (x + s * 0.1, 0.09, z - 0.01 - 0.05 * i)], [0.013, fat, fat * 0.8, 0.004], 8, 12))
        m.solid(body, Mat("#d8a028", rough=0.95, fuzz=0.4, stuff="moss"), sphere((0.022, 0.036, 0.024), 12).moved((s * 0.17, 0.185, -0.14)))  # Pollen.
    m.solid("head", black, rod([(0, 0.34, 0.29), (0, 0.28, 0.3)], [0.012, 0.004], 7, 4))
    m.pose("b", body=(-10, 0, 8))
    m.traits["flutters"] = 26
    return m


@toy
def crow() -> Model:
    black, sheen = plume("#1a1a20", 0.026), Mat("#16181f", rough=0.28, metal=0.15, fuzz=0, stuff="feather")
    b = bird("crow", black, body=(0.135, 0.145, 0.22), body_at=(0, 0.37, -0.02), lean=32, neck=(0.095, 0.075), head_at=(0, 0.69, 0.15), skull=0.082, wing=(sheen,), wing_long=0.46, legs=Mat("#24201f", rough=0.6, fuzz=0, stuff="scales"), leg_r=0.0135, toe=0.092, cover=black)
    m = b.m
    beak(b, 0.13, 0.03, 0.024, horn("#1c1a1c", 0.3), y=-0.004, hook=0.4, open_=24)
    t = m.bone("tail1", (0, 0.3, -0.22), "body")
    u = np.linspace(-1, 1, 11)
    feathers(m, t, np.stack([(q * 0.04, 0.29, -0.2) for q in u]), np.stack([(q * 0.24, -0.32, -1) for q in u]), 0.28 - 0.04 * np.abs(u), 0.03, [sheen], np.tile(vec((0, 1, -0.3)), (11, 1)), 0.0)
    eyes(b, 0.017, 0.014, 0.0155, side=62, iris="#2c1c10", white="#1c120a", pupil=34, ring=74, lid=hide("#2c2a30", 0.6), look=("open", "wide"))
    crow_out(m, 92)
    return m


@toy
def squirrel_helper() -> Model:
    red, white = coat("#a44a1e", 0.034), coat("#eee2ce", 0.034)
    b = sitter("squirrel-helper", red, under=white, high=0.44, plump=0.86, front=(0.034, 0.022), size=0.028, haunch=1.1, yaw=-14)
    m = b.m
    squirrelly(b, red, white, ("open", "soft"), (0, 0.605, 0.115), ((0, 0.42, 0.04), 0.076, 0.058))
    brush = coat("#94401a", 0.12)
    tail(b, [(0, 0.06, -0.2), (0.02, 0.12, -0.33), (0.05, 0.42, -0.38), (0.07, 0.72, -0.33), (0.07, 0.82, -0.42), (0.07, 0.76, -0.5)], [0.03, 0.05, 0.062, 0.06, 0.044, 0.016], [brush, brush, coat("#b05a28", 0.12), brush], steps=22)
    bunch = m.bone("bunch", (0, 0.38, 0.22), "body")
    cluster(m, (0, 0.42, 0.24), 0.17, 0.022, GRAPE, 6, bunch)
    wood = bark("#6c5a44", along="x")
    line = wander((-0.62, -0.055, 0), (0.62, -0.02, -0.02), 14, 0.02, 9)
    line[:, 1] = np.minimum(line[:, 1], -0.03)
    m.solid("root", wood, limb(line, 0.045, 0.024, 12, lumps=0.16, seed=3))
    for x, way in ((0.45, (0.7, 0.5, 0.4)), (-0.45, (-0.6, 0.6, 0.4)), (0.3, (0.3, -0.6, 0.7))):
        _leaf_on(m, "root", (x, -0.02, 0.03), way, 0.2, 0.06)
    for s, t in LR:
        m.pose("a", **{f"arm{t}": dict(r=(-66, s * -14, 0), t=(0, 0.02, 0))})
        m.pose("b", **{f"arm{t}": (-88, 0, s * 18)})
    m.pose("b", bunch=dict(t=(-0.28, -0.3, 0.12), r=(0, 0, -20)), head=(6, 0, 6))
    return m


# --- the lion and the mouse ----------------------------------------------------------------------


#: What a scene can move on a lion, and which of the real bones go with it.
LION_BONES = [
    ("body", ""), ("torso", "Coluna|root"), ("neck", "Pescoco1|Pescoco2"), ("neck.head", "Pescoco3|Cabeca"), ("head.jaw", "Maxilar"), ("head.earL", r"Orelha\.L"), ("head.earR", r"Orelha\.R"),
    ("armL", r"(Clavicula|Braco)\.L"), ("armL.elbowL", r"(Antebraco|Mao\d)\.L"), ("armR", r"(Clavicula|Braco)\.R"), ("armR.elbowR", r"(Antebraco|Mao\d)\.R"),
    ("legL", r"Femur\.L"), ("legL.kneeL", r"(Canela|Metatarso|Pe)\.L"), ("legR", r"Femur\.R"), ("legR.kneeR", r"(Canela|Metatarso|Pe)\.R"),
    ("tail1", "Rabo[1-4](_|$)"), ("tail1.tail2", "Rabo"),
]


def _lion(name: str, found: str, looks: tuple[str, str], yaw: float = 50) -> tuple[Model, Pelt]:
    """After the lioness by Pebegou. The mane is his own."""
    m = Model(name, yaw=yaw)
    p = pelt(m, found, LION_BONES, coat("#b88444", 0.012), pivots={"armL": r"Braco\.L", "armR": r"Braco\.R", "torso": "Coluna2", "head": "Pescoco3"})
    whisker = (np.abs(p.rgb * 255 - vec((211, 205, 200))) < 1.5).all(axis=1)
    p.grade((1.42, 1.34, 1.16), 0.98)
    head, face = p.at("Cabeca"), p.pull("Cabeca|Maxilar|Orelha")
    nose = p.v[(~whisker) & (face > 0.5)]
    nose = nose[nose[:, 2].argmax()]
    ahead = unit(nose - head)
    along = (p.v - head) @ ahead / np.linalg.norm(nose - head)  # 0 at the back of the skull, 1 at the nose.
    ears = p.pull("Orelha")
    # The mane: from just behind the face, over the neck and shoulders, and down the chest.
    chest = p.at("Pescoco1")
    front = np.clip(1 - np.linalg.norm((p.v - (chest + vec((0, -0.16, 0.06)))) * vec((1, 0.8, 1)), axis=1) / 0.27, 0, 1)
    mane = np.clip(p.pull("Pescoco") + smooth(front, 0, 0.4) + face * smooth(-along, -0.26, 0.02), 0, 1) * (1 - ears) * (1 - p.pull("Braco|Antebraco|Mao") * 0.85)
    mane[whisker] = 0
    inner = np.clip(p.pull("Cabeca|Maxilar"), 0, 1)
    p.long = np.where(mane > 0.02, 0.012 + mane * (0.185 - 0.105 * inner), p.long)
    p.v = p.v + p.n * (mane * (0.055 - 0.02 * inner))[:, None]
    away = unit((p.v - (head + chest) / 2) * vec((1, 1, 0.2)))
    p.lie = np.where(mane[:, None] > 0.05, away * 0.55 + vec((0, -0.5, -0.42)), p.lie)
    p.tint(mane * 0.85, "#94683a").tint(smooth(mane, 0.3, 1) * smooth(noise(p.v, 5, 3) * 0.12 - (p.v[:, 1] - head[1]) * 1.3 - along * 0.5, 0.02, 0.5), "#36241a", 0.9)
    under = np.clip(-p.n[:, 1], 0, 1) * p.pull("Coluna|Femur")
    p.long += under * 0.02
    tuft = p.pull("Rabo(9|10)")
    p.long += tuft * 0.06
    p.v += p.n * (tuft * 0.014)[:, None]
    p.tint(tuft, "#2c1a10")
    p.long[ears > 0.5] = 0.02
    p.bare(whisker, Mat("#e8e2d8", rough=0.4, fuzz=0))
    mouth = (p.rgb[:, 0] > p.rgb[:, 1] * 1.62) & (face > 0.5) & (along > 0.4) & (mane < 0.1)
    p.bare(mouth, Mat("#ffffff", rough=0.28, fuzz=0, stuff="leather"))
    pad = np.linalg.norm((p.v - nose + ahead * 0.012) * vec((0.75, 1, 1)), axis=1) < 0.026
    p.tint(pad, "#4c2c26", 0.8).bare(pad, Mat("#ffffff", rough=0.34, fuzz=0, stuff="leather"))
    look(m, p, iris="#b07a24", pupil=17, ring=58, size=1.12, side=30, up=6, lid=Mat("#8a6438", rough=0.7, fuzz=0.2, stuff="skin"), looks=looks)
    m.traits["quad"] = 1
    return m, p


@toy
def lion_sleep() -> Model:
    m, _ = _lion("lion-sleep", "lion-sleep", ("shut", "shut"), 46)
    m.pose("b", torso=dict(s=(1.02, 1.03, 1.0)), head=(-3, 0, 3))
    return m


@toy
def lion_roar() -> Model:
    m, _ = _lion("lion-roar", "lion-roar", ("cross", "cross"), 44)
    m.pose("a", jaw=(-20, 0, 0), head=(4, 0, 0))
    m.pose("b", neck=(-8, 0, 0), head=(-10, 0, 0), jaw=(8, 0, 0))
    return m


@toy
def lion_laugh() -> Model:
    m, _ = _lion("lion-laugh", "lion-sit", ("soft", "shut"), 34)
    m.pose("b", neck=(-8, 0, 0), head=(-12, 0, 6), jaw=(22, 0, 0))
    return m


@toy
def lion_net() -> Model:
    m, p = _lion("lion-net", "lion-lie", ("sad", "worry"), 46)
    rope = Mat("#a08858", rough=0.95, fuzz=0.1, stuff="thatch")
    net = m.bone("net", (0, 0.5, 0), "body")
    # The net lies over him: a cloth that has fallen as far as his back lets it.
    n = 34
    gx, gz = np.meshgrid(np.linspace(-0.62, 0.62, n), np.linspace(-1.02, 1.06, n), indexing="ij")
    high = np.zeros_like(gx)
    body = p.v[p.pull("Rabo") < 0.3]
    for a in range(n):
        for b in range(n):
            d = np.hypot(body[:, 0] - gx[a, b], body[:, 2] - gz[a, b])
            high[a, b] = max(0.0, float((body[:, 1] - d * 1.15).max()))
    high = np.maximum(high + 0.045, 0.014)
    at = lambda a, b: (float(gx[a, b]), float(high[a, b]), float(gz[a, b]))  # noqa: E731
    for way in (1, -1):
        for k in range(-n, 2 * n, 3):
            line = [at(a, k + way * a) for a in range(n) if 0 <= k + way * a < n]
            if len(line) > 3:
                m.solid(net, rope, rod(line[:: 2 if len(line) > 6 else 1], 0.0062, 5, max(6, len(line))))
    edge = [at(a, 0) for a in range(0, n, 3)] + [at(n - 1, b) for b in range(0, n, 3)] + [at(a, n - 1) for a in range(n - 1, -1, -3)] + [at(0, b) for b in range(n - 1, -1, -3)]
    m.solid(net, rope, rod(edge, 0.011, 7, 90))
    m.pose("a", head=(8, 0, -4))
    m.pose("b", head=(-6, 0, 8), jaw=(12, 0, 0), net=dict(s=(1.02, 1.03, 1.02)))
    return m


#: The bones of an animal whose skeleton the studio made: see the chains in studio/beasts.py.
OUR_BONES = [
    ("body", ""), ("torso", "hips|spine"), ("neck", "neck"), ("neck.head", "head"), ("armL", "armL$"), ("armL.elbowL", "armL"), ("armR", "armR$"), ("armR.elbowR", "armR"),
    ("legL", "legL$"), ("legL.kneeL", "legL"), ("legR", "legR$"), ("legR.kneeR", "legR"), ("tail1", "tail2?$"), ("tail1.tail2", "tail"),
]


def _grey_mouse(name: str, found: str, looks: tuple[str, str], yaw: float, scale: float = 1.0, on: tuple[Model, str, Vec] | None = None) -> tuple[Model, Pelt]:
    """A house mouse, after the laboratory mouse by Just8, which had no coat. It can sit `on` somebody else's bone."""
    if on:
        m, seat, at = on
        p = pelt(m, found, [(f"{seat}.pal", "")], coat("#75624e", 0.02 * scale), scale=scale)
        p.shift(at)
        m.bone("pal", at, seat)
    else:
        m = Model(name, yaw=yaw)
        m.traits["quad"] = 1
        p = pelt(m, found, OUR_BONES, coat("#75624e", 0.02 * scale), scale=scale)
    holder, tag = ("pal", "P") if on else ("head", "")
    skin = p.rgb.copy()
    bare = smooth((skin[:, 0] - skin[:, 1]) / (skin[:, 0] + 1e-6), 0.185, 0.235)
    # What was its belly, whichever way up it is sitting.
    tone = 0.9 + 0.2 * noise(p.v / scale, 18, 3)[:, None]
    under = smooth(_below(p), -0.1, 0.65)
    grey = np.array(Mat("#6c5a48").rgb) * tone
    pale = np.array(Mat("#b4a48c").rgb) * tone
    fur = grey * (1 - under[:, None]) + pale * under[:, None]
    p.rgb = fur * (1 - bare[:, None]) + skin * vec((0.86, 0.74, 0.7)) * bare[:, None]
    p.long *= (1 - bare) * (1 - 0.55 * p.pull("head"))
    p.bare(bare > 0.6, Mat("#ffffff", rough=0.5, fuzz=0.3, stuff="skin"))
    dark = (skin.max(axis=1) < 0.35) & (p.pull("head") > 0.5)
    p.long[dark] = 0
    look(m, p, iris="#0c0806", white="#0c0806", pupil=60, ring=70, size=1.0, side=52, up=10, deep=0.25, lid=Mat("#5a4a3c", rough=0.7, fuzz=0.2, stuff="skin"), looks=looks, bone=holder, tag=tag)
    # Whiskers.
    face = p.v[p.pull("head") > 0.5]
    nose = face[face[:, 2].argmax()]
    hair = Mat("#d8d0c4", rough=0.4, fuzz=0)
    r = np.random.default_rng(5)
    for s in (1, -1):
        for i in range(8):
            a = nose + vec((s * 0.045, 0.02 - 0.012 * (i % 3), -0.1 - 0.012 * i)) * scale
            way = unit(vec((s, r.uniform(-0.35, 0.4), r.uniform(-0.5, 0.25))))
            b = a + way * r.uniform(0.2, 0.34) * scale
            m.solid(holder, hair, rod([a, (a + b) / 2 + vec((0, 0.02 * scale, 0)), b], [0.0032 * scale, 0.002 * scale, 0.0006 * scale], 4, 6))
    return m, p


def _below(p: Pelt, front: str = "neck", back: str = "hips") -> np.ndarray:
    """How much of each point faces the ground when the animal is on all fours, from -1 to 1."""
    spine = p.at(front) - p.at(back)
    down = np.cross(unit(spine), vec((1, 0, 0)))
    down = down if down[1] < 0 or spine[1] > abs(spine[2]) else -down
    if spine[1] > abs(spine[2]):  # Sitting up, its belly faces forwards.
        down = down if down[2] > 0 else -down
    return p.n @ unit(down)


@toy
def mouse_run() -> Model:
    m, _ = _grey_mouse("mouse-run", "mouse-run", ("open", "wide"), 58)
    m.pose("a", armL=(16, 0, 0), armR=(-14, 0, 0), legL=(-12, 0, 0), legR=(14, 0, 0))
    m.pose("b", body=dict(t=(0, 0.04, 0)), armL=(-22, 0, 0), armR=(18, 0, 0), legL=(20, 0, 0), legR=(-18, 0, 0), head=(-8, 0, 0))
    m.traits["runs"] = 1
    return m


@toy
def mouse_plead() -> Model:
    m, _ = _grey_mouse("mouse-plead", "mouse-beg", ("worry", "wide"), 38)
    m.pose("a", armL=(-8, -26, 0), armR=(-8, 26, 0), head=(-6, 0, 5))
    m.pose("b", armL=(-46, -8, 0), armR=(-30, 8, 0), head=(-12, 0, -6))
    return m


@toy
def mouse_nibble() -> Model:
    m, _ = _grey_mouse("mouse-nibble", "mouse-beg", ("soft", "wide"), 30)
    rope = Mat("#a08858", rough=0.95, fuzz=0.1, stuff="thatch")
    whole, cut_ = m.bone("rope", (0, 0.62, 0.2), "root"), m.bone("ends", (0, 0.62, 0.2), "root")

    def twisted(bone: str, points: Sequence[Vec], steps: int) -> None:
        path = curve(points, steps)
        way = unit(np.gradient(path, axis=0))
        x = unit(np.cross(way, vec((0.2, 0.1, 1))))
        z = np.cross(way, x)
        for i in range(3):
            a = np.linspace(0, steps * 0.62, steps + 1) + i * 2.094
            m.solid(bone, rope, rod([tuple(q) for q in path + x * (np.cos(a) * 0.0115)[:, None] + z * (np.sin(a) * 0.0115)[:, None]], 0.0125, 7, steps, smooth=False))

    twisted(whole, [(0.3, 0.0, 0.16), (0.14, 0.4, 0.2), (0.06, 0.66, 0.2), (0.18, 1.14, 0.12)], 40)
    twisted(cut_, [(0.3, 0.0, 0.16), (0.2, 0.26, 0.2), (0.16, 0.42, 0.24)], 20)
    twisted(cut_, [(0.18, 1.14, 0.12), (0.12, 0.92, 0.17), (0.2, 0.76, 0.22)], 20)
    r = np.random.default_rng(3)
    for at, up in (((0.16, 0.42, 0.24), 1), ((0.2, 0.76, 0.22), -1)):
        for i in range(26):
            d = unit(vec((r.normal(0, 0.5), up, r.normal(0, 0.5))))
            m.solid(cut_, rope, rod([at, vec(at) + d * r.uniform(0.02, 0.055)], [0.0022, 0.0006], 4, 2))
    m.only("a", whole)
    m.only("b", cut_)
    m.pose("a", armL=(-4, -20, 0), armR=(-14, 26, 0), head=(6, 8, 0))
    m.pose("b", armL=(-50, 0, 20), armR=(-50, 0, -20), head=(-10, 0, 0))
    return m


@toy
def lion_friends() -> Model:
    m, lion = _lion("lion-friends", "lion-lie", ("soft", "open"), 46)
    # The mouse sits between his ears.
    top = lion.v[(np.abs(lion.v[:, 0]) < 0.04) & (lion.pull("Cabeca|Pescoco3") > 0.5)]
    top = top[top[:, 1].argmax()]
    _grey_mouse("", "mouse-beg", ("open", "soft"), 0, 0.3, on=(m, "head", vec((0, top[1] + 0.02, top[2]))))
    lion.long *= 1 - 0.75 * np.clip(1 - np.linalg.norm(lion.v - top, axis=1) / 0.16, 0, 1)
    m.pose("b", head=(-6, 0, 4), jaw=(14, 0, 0), pal=(0, 24, 0))
    return m


@toy
def meerkat() -> Model:
    """After the meerkat by zawboo."""
    m = Model("meerkat", yaw=24)
    p = pelt(m, "meerkat", OUR_BONES, coat("#a88254", 0.014))
    p.grade((1.45, 1.36, 1.26), 0.94)
    flesh = np.isin(p.part, (2, 3, 4, 5, 6))
    p.long *= 1 - 0.55 * p.pull("head") - 0.4 * p.pull("[13]$|leg.4")
    p.bare(flesh, Mat("#ffffff", rough=0.3, fuzz=0, stuff="leather"))
    p.long[p.part == 0] = 0
    head_ = p.pull("head") > 0.5
    tip = p.v[head_][p.v[head_][:, 2].argmax()]
    p.bare(np.linalg.norm(p.v - tip, axis=1) < 0.018, Mat("#ffffff", rough=0.3, fuzz=0, stuff="leather"))
    look(m, p, iris="#4a2810", white="#160e08", pupil=36, ring=70, size=1.02, side=38, up=6, lid=Mat("#241a14", rough=0.6, fuzz=0.2, stuff="skin"), looks=("open", "wide"))
    m.pose("b", armL=(-34, 0, 14), armR=(-34, 0, -14), head=(10, 0, 0))
    return m


# --- the wolf, and the dogs ----------------------------------------------------------------------


