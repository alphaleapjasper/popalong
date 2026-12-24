"""Heroes of the old stories. Many are the same animal in different moods, so each is made by one helper."""
from forest import bunny_head, foxy, mousey, prickly, squirrelly
from growth import bark, blades, bloom, cluster, leafy, leaves, limb, petal, scatter, sprigs, wander
from jungle import _leaf_on
from kinds import *  # noqa: F403
from workshop import toy

INNER = hide("#c89484", 0.6)
WOOLLEN = knitted("#9c2c24")
GRAPE = Mat("#4c2c50", rough=0.3, fuzz=0.35)


def scarf(m: Model, y: float, r: float, mat: Mat, z: float = 0.0, side: int = 1, flying: bool = False, thick: float = 0.024, bone: str = "body") -> None:
    """Knitted, wound once round the neck, with a fringe on the end."""
    c = m.clay(k=0.012, detail=80, tris=2000, joint=0.02)
    c.ring(bone, (0, y, z), r, thick, mat, rot=(8, 0, 0))
    c.ring(bone, (0, y - thick * 0.8, z + 0.006), r * 1.04, thick * 0.86, mat, rot=(3, 0, 5))
    c.weather(thick * 0.24, 22, 3, 2)
    t = m.bone("tail2" if "tail2" not in m.bones else "scarf", (side * r * 0.6, y, z + r * 0.7), bone)
    end = m.clay(k=0.008, detail=80, tris=1100, joint=0.02)
    if flying:
        path = curve([(-side * r * 0.4, y, z - r * 0.8), (-side * r * 1.6, y + 0.05, z - r * 1.9), (-side * r * 2.6, y + 0.0, z - r * 2.6), (-side * r * 3.3, y + 0.05, z - r * 3.4)], 12)
    else:
        path = curve([(side * r * 0.62, y, z + r * 0.8), (side * r * 0.72, y - 0.07, z + r * 1.02), (side * r * 0.8, y - 0.2, z + r * 1.0)], 10)
    for a, b in zip(path[:-1], path[1:]):
        mid = (a + b) / 2
        way = unit(b - a)
        across = unit(np.cross(way, vec((0.25, 0.1, 1)) if not flying else vec((0.2, 1, 0))))
        frame = np.stack([across, way, np.cross(across, way)], axis=1)
        end.box(t, tuple(mid), (thick * 1.45, float(np.linalg.norm(b - a)) * 0.75, thick * 0.28), thick * 0.26, mat, tuple(angles(frame)))
    tip, way = path[-1], unit(path[-1] - path[-2])
    across = unit(np.cross(way, vec((0.25, 0.1, 1)) if not flying else vec((0.2, 1, 0))))
    for i in range(9):
        p = tip + across * thick * 1.35 * (i - 4) / 4
        m.solid(t, mat, rod([p - way * 0.004, p + way * thick * 1.1 + across * 0.002 * math.sin(i * 3)], [thick * 0.12, thick * 0.08], 5, 2))


# --- the hare and the tortoise -------------------------------------------------------------------


def _hare(name: str, look: tuple[str, str], flying: bool = False) -> Build:
    """A brown hare: rangier than a rabbit, with amber eyes and black tips to its ears."""
    fur_, belly = coat("#8c6238", 0.03), coat("#dccdb0", 0.03)
    b = upright(name, fur_, under=belly, head_y=0.77, plump=0.92, shoulders=0.082, arm_r=(0.031, 0.021), leg_r=(0.062, 0.025), size=0.03, foot_size=0.034, foot_long=2.3)
    bunny_head(b, fur_, belly, look, (0, 0.765, 0.03), ((0, 0.6, 0.0), 0.066, 0.05), iris="#b07420", ear_long=0.29, down=6, big=0.98, tip=coat("#1c1614", 0.016))
    m = b.m
    t = m.bone("tail1", (0, 0.38, -0.1), "body")
    b.c.ball(t, (0, 0.395, -0.115), (0.026, 0.04, 0.026), wool("#e8e0d0", 0.03), k=0.012)
    scarf(m, 0.655, 0.066, WOOLLEN, 0.004, flying=flying)
    return b


@toy
def hare_ready() -> Model:
    b = _hare("hare-ready", ("open", "wide"))
    b.m.pose("a", armL=(-20, 0, -34), armR=(-20, 0, 34))
    b.m.pose("b", armL=(0, 0, 88), armR=(0, 0, -88), legL=(-34, 0, 0), legR=(24, 0, 0), head=(-10, 0, 6))
    return b.m


@toy
def hare_run() -> Model:
    b = _hare("hare-run", ("open", "wide"), flying=True)
    m = b.m
    m.yaw = 62
    m.pose("a", body=(26, 0, 0), head=(-20, 0, 0), legL=(-52, 0, 0), legR=(46, 0, 0), armL=(52, 0, 20), armR=(-62, 0, -12), earL=(-34, 0, 0), earR=(-34, 0, 0))
    m.pose("b", body=dict(r=(48, 0, 0), t=(0, 0.06, 0)), head=(-40, 0, 0), legL=(48, 0, 0), legR=(66, 0, 0), armL=(-108, 0, 0), armR=(-96, 0, 0), earL=(-52, 0, 0), earR=(-52, 0, 0))
    m.traits["runs"] = 1
    return m


@toy
def hare_nap() -> Model:
    b = _hare("hare-nap", ("shut", "shut"))
    m = b.m
    m.yaw = 0
    nap = dict(armL=(0, 0, 88), armR=(0, 0, -8), legL=(-10, 0, 14), legR=(-26, 0, -4), earL=(0, 0, -30), earR=(-20, 0, 8))
    for which, turn_ in (("a", 0), ("b", -7)):
        # Flat on his back in the grass, head to the left, one ankle over the other.
        m.pose(which, body=dict(r=(-16, 0, 74), t=(0.24, -0.21, 0.0)), head=(6, 0, 10 + turn_), **nap)
    m.pose("b", torso=dict(s=(1.08, 1.0, 1.16)))
    r = np.random.default_rng(3)
    for i, mat in enumerate((leafy("#6d8a3a"), leafy("#86a04a"), leafy("#a89c5c"))):
        spots = scatter(70, 0.56, 0.2, i, -0.01)
        m.solid("root", mat, blades(spots, r.uniform(0.07, 0.2, 70), 0.0055, 0.5, i, 3))
    return m


@toy
def hare_late() -> Model:
    b = _hare("hare-late", ("worry", "worry"))
    m = b.m
    m.pose("a", body=(14, 0, 0), head=(10, 0, -6), armL=(-20, 0, 6), armR=(-20, 0, -6), earL=(24, 0, -44), earR=(16, 0, 34))
    m.pose("b", armL=(-104, 0, -34), armR=(-104, 0, 34), head=(-6, 0, 4))
    sweat = m.bone("sweat", (0.12, 0.82, 0.08), "head")
    drops(m, sweat, [(0.115, 0.86, 0.05), (0.13, 0.79, 0.06)], 0.0085)
    m.only("a", sweat)
    return m


def _shell(m: Model, bone: str, at: Vec, size: Vec, way: np.ndarray, detail: int = 130) -> None:
    """A tortoise's shell: a high dome of horny plates, each with a ring for every summer."""
    c = m.clay(k=0.006, detail=detail, tris=9000, joint=0.01)
    c.exact = False
    horn_ = Mat("#6c5430", rough=0.36, fuzz=0, stuff="leather")
    p0, (w, h, d) = vec(at), size
    centres = [(0, 1, 0)] + [(math.sin(a) * 0.62, 0.78, math.cos(a) * 0.62) for a in np.arange(5) * 1.2566 + 0.63] + [(math.sin(a) * 0.93, 0.36, math.cos(a) * 0.93) for a in np.arange(10) * 0.6283 + 0.31]
    centres_ = unit(np.asarray(centres))

    def local(p: np.ndarray) -> np.ndarray:
        return ((p - p0) @ way) / vec(size)

    def plates(p: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        q = unit(local(p))
        near = np.sort(np.arccos(np.clip(q @ centres_.T, -1, 1)), axis=1)
        return near[:, 0], near[:, 1] - near[:, 0]

    def dome(p: np.ndarray) -> np.ndarray:
        q = local(p)
        r = np.linalg.norm(q, axis=1)
        mid, gap = plates(p)
        lift = 0.055 * np.clip(1 - mid / 0.62, 0, 1) + 0.03 * np.clip(gap / 0.12, 0, 1) - 0.012 * np.abs(np.sin(mid * 34)) * np.clip(gap / 0.1, 0, 1)
        return (r - 1 - lift + 0.05) * min(size) * 0.8

    reach = max(size) * 1.25
    c._add([(bone, horn_, dome)], None, p0 - reach, p0 + reach)
    c.cut(lambda p: ((p - p0) @ way)[:, 1] + h * 0.02, 0.006)
    c.patch(lambda p: 0.11 - plates(p)[1] - 0.0 + 0.03 * noise(p, 16, 3), Mat("#2c2014", rough=0.42, fuzz=0, stuff="leather"))
    c.patch(lambda p: plates(p)[0] - 0.13 + 0.05 * noise(p, 14, 5), Mat("#a8843c", rough=0.36, fuzz=0, stuff="leather"))
    rim = m.clay(k=0.01, detail=90, tris=2400, joint=0.01)
    for i in range(24):
        a = i * 2 * math.pi / 24
        e = p0 + way @ (vec((math.sin(a) * w * 0.99, h * 0.03, math.cos(a) * d * 0.99)))
        rim.ball(bone, tuple(e), (w * 0.135, h * 0.105, d * 0.135), Mat("#7c6034" if i % 2 else "#5c4628", rough=0.4, fuzz=0, stuff="leather"), tuple(angles(way)))
    rim.disc(bone, tuple(p0 + way @ vec((0, -h * 0.04, 0))), max(w, d) * 0.94, h * 0.06, h * 0.05, Mat("#a88c54", rough=0.5, fuzz=0, stuff="leather"), rot=tuple(angles(way)))


def _tortoise(name: str, standing: bool, look: tuple[str, str]) -> Build:
    skin = Mat("#7c7456", rough=0.6, fuzz=0, stuff="scales")
    if standing:
        b = upright(name, skin, under=Mat("#a8905c", rough=0.5, fuzz=0, stuff="leather"), plump=1.42, head_y=0.76, shoulders=0.12, arm_r=(0.046, 0.04), leg_r=(0.056, 0.05), size=0.044, foot_size=0.05, foot_long=1.1, hips=1.05)
        m, c = b.m, b.c
        _shell(m, "body", (0, 0.5, -0.06), (0.2, 0.19, 0.25), turn((-90, 0, 0)))
        at, neck, down = (0, 0.79, 0.07), ((0, 0.6, 0.0), 0.06, 0.05), 8
    else:
        b = quad(name, skin, high=0.3, long=0.19, chest=(0.16, 0.11, 0.13), rump=(0.16, 0.11, 0.13), stance=(1.05, 1.05), front=(0.075, 0.062, 0.056, 0.052), back=(0.078, 0.064, 0.056, 0.052), foot="round", size=0.062, yaw=52, neck_at=(0, 0.24, 0.26))
        m, c = b.m, b.c
        for t in ("FL", "FR", "BL", "BR"):
            x, _, z = m.bones[f"leg{t}"].at
            for i in (-1.2, -0.4, 0.4, 1.2):
                p = vec((x * 1.05 + i * 0.024, 0.02, z + 0.062))
                m.solid(f"leg{t}", CLAW, rod([p, p + vec((0, -0.01, 0.022))], [0.01, 0.0025], 7, 3))
        _shell(m, "torso", (0, 0.2, -0.02), (0.285, 0.29, 0.345), np.eye(3, dtype=F))
        t_ = m.bone("tail1", (0, 0.16, -0.32), "body")
        c.limb(t_, (0, 0.16, -0.28), (0, 0.09, -0.4), 0.034, 0.008, skin, k=0.03)
        at, neck, down = (0, 0.42, 0.46), ((0, 0.22, 0.24), 0.07, 0.05), 10
    head(b, at, down, (0.068, 0.06, 0.078), (0.108, 0.012, 0.05, 0.036), skin, wide=1.12, neck=neck, k=0.035)
    c.weather(0.0045, 20, 4, 3, True)
    lips(b, -0.022, 0.066, -0.01, smile=0.16, mat=Mat("#2c281c", rough=0.5, fuzz=0), thick=0.0034)
    c.patch(lambda p: d_ball(p, tuple(b.on_head(0, -0.01, 0.105)), (0.05, 0.034, 0.03)), Mat("#5c5234", rough=0.4, fuzz=0, stuff="leather"), on="head")
    for s in (-1, 1):
        p, n = c.hit(b.on_head(s * 0.0115, 0.006, 0.8), -(b.tilt @ vec((0, 0, 1))))
        m.solid("head", Mat("#1c180c", rough=0.5, fuzz=0), sphere((0.0036, 0.0036, 0.002), 7).moved(p, facing(n)))
    eyes(b, 0.046, 0.013, 0.0185, side=54, iris="#5c3c1c", pupil=32, lid=skin, look=look)
    cap = fabric("#34568c")
    hat = m.clay(k=0.012, detail=90, tris=2600, joint=0.01)
    hat.ball("head", tuple(b.on_head(0, 0.026, -0.008)), (0.079, 0.064, 0.086), cap, (down, 0, 0))
    hat.disc("head", tuple(b.on_head(0, 0.034, 0.078)), 0.06, 0.0045, 0.004, cap, rot=(down + 10, 0, 0), k=0.014)
    to = np.linalg.inv(b.tilt)
    hat.cut(lambda p: ((p - b.skull) @ to.T)[:, 1] - 0.029 + 0.05 * ((p - b.skull) @ to.T)[:, 2], 0.003)
    hat.bumps.append(lambda p: 0.0012 * np.cos(np.arctan2(p[:, 0], ((p - b.skull) @ to.T)[:, 2]) * 8) ** 12 * -1)
    m.solid("head", cap, sphere(0.0085, 10).moved(b.on_head(0, 0.091, -0.008)))
    return b


@toy
def tortoise_ready() -> Model:
    b = _tortoise("tortoise-ready", False, ("open", "wide"))
    b.m.yaw = 40
    b.m.pose("b", head=(-10, 0, 8), legFL=dict(r=(-80, 24, 0), t=(0, 0.02, 0.04)))
    return b.m


@toy
def tortoise_walk() -> Model:
    b = _tortoise("tortoise-walk", False, ("open", "soft"))
    m = b.m
    m.pose("a", legFL=(-20, 0, 0), legBR=(-18, 0, 0), legFR=(16, 0, 0), legBL=(16, 0, 0))
    m.pose("b", legFL=(20, 0, 0), legBR=(20, 0, 0), legFR=(-24, 0, 0), legBL=(-22, 0, 0), head=dict(t=(0, 0.0, 0.05), r=(6, 0, 0)))
    sweat = m.bone("sweat", (0, 0.5, 0.45), "head")
    drops(m, sweat, [(0.095, 0.47, 0.44), (0.105, 0.41, 0.42)], 0.009)
    m.only("b", sweat)
    m.traits["walks"] = 1
    return m


def trophy(m: Model, bone: str, at: Vec, size: float) -> None:
    profile = [(0, 0), (0.34, 0), (0.34, 0.05), (0.3, 0.08), (0.2, 0.11), (0.1, 0.18), (0.08, 0.26), (0.12, 0.3), (0.08, 0.34), (0.07, 0.42), (0.2, 0.5), (0.33, 0.64), (0.39, 0.82), (0.41, 1.02), (0.44, 1.05), (0.42, 1.07), (0.38, 1.05), (0.35, 0.82), (0.0, 0.62)]
    m.solid(bone, GOLD, lathe([(x * size, y * size) for x, y in profile], 40, 40).moved(at))
    for s in (-1, 1):
        m.solid(bone, GOLD, rod([vec(at) + vec((s * x * size, y * size, 0)) for x, y in ((0.4, 0.95), (0.56, 1.0), (0.66, 0.84), (0.56, 0.68), (0.34, 0.66))], size * 0.035, 9, 18))


@toy
def tortoise_win() -> Model:
    b = _tortoise("tortoise-win", True, ("open", "wide"))
    m = b.m
    cup = m.bone("cup", (0.18, 0.33, 0.06), "armL")
    trophy(m, cup, (0.21, 0.27, 0.1), 0.19)
    m.pose("a", armL=(-40, 0, -14))
    m.pose("b", armL=(0, 0, 88), cup=(0, 0, -88), armR=(0, 0, -88), head=(-10, 0, 6), legR=(-22, 0, 0))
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
    eyes(b, 0.075, 0.018, 0.0205, side=58, iris="#140e0a", white="#140e0a", pupil=40, ring=80, lid=hide("#6c5a44", 0.6), look=("open", "wide"))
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
    m = Model("ladybird", yaw=34)
    body = m.bone("body", (0, 0.2, 0))
    torso = m.bone("torso", (0, 0.2, 0), body)
    m.bone("head", (0, 0.26, 0.24), body)
    red, black, white = Mat("#a8200f", rough=0.13, fuzz=0, stuff="plain"), Mat("#14100e", rough=0.22, fuzz=0, stuff="plain"), Mat("#e4dcc8", rough=0.24, fuzz=0)
    c = m.clay(k=0.03, detail=110, tris=4200)
    c.ball(torso, (0, 0.2, -0.06), (0.25, 0.1, 0.3), black)
    c.ball(torso, (0, 0.27, 0.2), (0.17, 0.12, 0.1), black, k=0.03)
    c.ball("head", (0, 0.23, 0.31), (0.1, 0.075, 0.07), black, k=0.012)
    for s in (-1, 1):
        c.spot((s * 0.13, 0.32, 0.23), (0.05, 0.05, 0.06), white, on=torso)
        c.spot((s * 0.045, 0.26, 0.37), (0.02, 0.014, 0.03), white, on="head")
    for s, t in LR:
        w = m.bone(f"wing{t}", (s * 0.05, 0.42, 0.13), body)
        case = m.clay(k=0.004, detail=110, tris=4600, joint=0.004)
        case.ball(w, (0, 0.21, -0.07), (0.305, 0.27, 0.33), red)
        case.cut(lambda p, s=s: s * p[:, 0] - 0.002, 0.004)
        case.cut(lambda p: p[:, 1] - 0.165, 0.006)
        case.cut(lambda p: d_ball(p, (0, 0.2, -0.07), (0.285, 0.255, 0.31)), 0.003)
        case.cut(lambda p: 0.19 - p[:, 2] + 0.5 * np.clip(np.abs(p[:, 0]) - 0.1, 0, 1), 0.006)
        for x, y, z, q in ((0.15, 0.44, 0.02, 0.05), (0.09, 0.47, -0.17, 0.052), (0.24, 0.32, -0.08, 0.052), (0.13, 0.36, -0.29, 0.044)):
            case.spot((s * x, y, z), (q, q, q), black, on=w)
        case.spot((0, 0.47, 0.13), (0.045, 0.06, 0.05), black, on=w)
        under = m.bone(f"fly{t}", (s * 0.05, 0.38, 0.05), body)
        _membrane(m, under, (s * 0.05, 0.38, 0.05), s, 0.42, 0.15, -0.35)
        m.only("b", under)
        m.pose("b", **{f"wing{t}": (0, s * -52, s * 26)})
        for i in range(3):
            g = m.bone(f"leg{'FMB'[i]}{t}", (s * 0.16, 0.14, 0.12 - i * 0.15), body)
            m.solid(g, black, rod([(s * 0.14, 0.15, 0.12 - i * 0.15), (s * 0.29, 0.14, 0.15 - i * 0.18), (s * 0.33, 0.01, 0.16 - i * 0.2), (s * 0.36, 0.006, 0.18 - i * 0.2)], [0.0155, 0.013, 0.007, 0.004], 8, 14))
        m.solid("head", black, rod([(s * 0.05, 0.25, 0.36), (s * 0.09, 0.29, 0.42), (s * 0.13, 0.28, 0.45)], [0.0062, 0.0055, 0.0115], 8, 10))
        m.solid("head", Mat("#0c0a08", rough=0.08, fuzz=0), sphere((0.022, 0.026, 0.026), 16).moved((s * 0.082, 0.25, 0.345)))
        m.solid("head", GLINT, sphere(0.0036, 6).moved((s * 0.082 - 0.006, 0.264, 0.367)))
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


@toy
def fox_hungry() -> Model:
    b = _vest_fox("fox-hungry", ("open", "wide"))
    b.m.pose("a", head=(-14, 0, 6), armL=(-46, 0, -48), armR=(-46, 0, 48))
    b.m.pose("b", head=(-6, 0, -6), armL=(-66, 0, -56), armR=(0, 0, -34))
    return b.m


@toy
def fox_jump() -> Model:
    b = _vest_fox("fox-jump", ("open", "wide"))
    b.m.pose("a", body=dict(r=(8, 0, 0), t=(0, -0.035, 0)), legL=(-24, 0, 6), legR=(-24, 0, -6), armL=(44, 0, 18), armR=(44, 0, -18), head=(-26, 0, 0))
    b.m.pose("b", body=dict(t=(0, 0.1, 0), s=(0.97, 1.05, 0.97)), armL=(0, 0, 88), armR=(0, 0, -88), legL=(28, 0, 8), legR=(8, 0, -8), head=(-18, 0, 0), tail1=(-30, 0, 0))
    return b.m


def tin_star(m: Model, bone: str, at: Vec, r: float, mat: Mat, rot: Vec = (0, 0, 0)) -> None:
    c = m.clay(k=0.002, detail=44, tris=320, joint=0.01)
    c.slab(bone, at, star(5, r, r * 0.44), r * 0.05, mat, rot, soft=r * 0.04, puff=0.12)


@toy
def fox_fall() -> Model:
    b = _vest_fox("fox-fall", ("worry", "shut"), 20, 14)
    m = b.m
    m.pose("a", body=dict(r=(-10, 0, -12), t=(0, 0.08, 0)), armL=(0, 0, 96), armR=(0, 0, -96), legL=(-40, 0, 12), legR=(20, 0, -10), head=(-6, 0, -8))
    m.pose("b", body=dict(t=(0, -0.26, 0)), legL=(-86, 22, 0), legR=(-86, -22, 0), armL=(-24, 0, 10), armR=(0, 0, -148), head=(8, 0, 10))
    stars_ = m.bone("spinstars", (0, 0.96, 0.02), "head")
    for i in range(4):
        a = i * math.pi / 2
        tin_star(m, stars_, (math.sin(a) * 0.15, 0.95, math.cos(a) * 0.13), 0.028, Mat("#f0c860", rough=0.3, glow=0.6, fuzz=0), (0, math.degrees(a), 0))
    m.traits["spinstars"] = "y"
    m.only("b", stars_)
    return m


@toy
def fox_cross() -> Model:
    b = _vest_fox("fox-cross", ("cross", "shut"), 0)
    for which in "ab":
        b.m.pose(which, armL=(-70, 0, -62), armR=(-60, 0, 62))
    b.m.pose("a", head=(6, 0, 0))
    b.m.pose("b", head=(-22, 34, 0), body=(0, 12, 0))
    return b.m


@toy
def fox_happy() -> Model:
    b = _vest_fox("fox-happy", ("open", "soft"), 12, 14)
    m = b.m
    bunch = m.bone("bunch", (0, 0.52, 0.16), "body")
    cluster(m, (0, 0.55, 0.17), 0.13, 0.0165, GRAPE, 3, bunch)
    _leaf_on(m, bunch, (0, 0.575, 0.17), (0.7, 0.4, 0.5), 0.08, 0.034)
    m.only("b", bunch)
    m.pose("a", armL=(0, 0, 78), armR=(0, 0, -18))
    m.pose("b", armL=(-86, 0, -40), armR=(-86, 0, 40), head=(4, 0, 6))
    return m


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
    eyes(b, 0.058, 0.014, 0.0155, side=62, iris="#2c1c10", white="#1c120a", pupil=34, ring=74, lid=hide("#2c2a30", 0.6), look=("open", "wide"))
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


def _lion(name: str, look: tuple[str, str], open_: float = 20, shut: float = 0, teeth: float = 0.026) -> Build:
    gold, pale, mane, dark = coat("#b88444", 0.02), coat("#dcc4a0", 0.024), coat("#8c5428", 0.17), coat("#5c3418", 0.16)
    b = sitter(name, gold, high=0.5, plump=1.12, front=(0.062, 0.046), size=0.056, chest=1.16, wide=1.12, yaw=20)
    m, c = b.m, b.c
    head(b, (0, 0.72, 0.14), 6, (0.112, 0.1, 0.112), (0.204, 0.038, 0.064, 0.048), gold, snout=gold, wide=1.36, cheek=0.056, brow=0.026, neck=((0, 0.48, 0.05), 0.12, 0.1), k=0.045)
    jaw(b, (0, -0.074, 0.03), (0, -0.09, 0.156), (0.042, 0.032), pale, wide=1.14, open_=open_, shut=shut, teeth=teeth)
    lips(b, -0.078, 0.06, 0.07, smile=0.32, split=0.03, thick=0.005)
    if max(open_, shut) > 14:
        fangs(b, 0.034, -0.078, 0.168, 0.038)
    to = np.linalg.inv(b.tilt)
    c.patch(lambda p: d_ball(((p - b.skull) @ to.T) * vec((1, 1, 1)), (0, -0.072, 0.17), (0.084, 0.042, 0.066)), pale, on="head")
    nosepad(b, (0, -0.018, 0), (0.031, 0.0215, 0.02), Mat("#7c4a40", rough=0.32, fuzz=0, stuff="leather"))
    ear(b, (0.082, 0.078, -0.006), 0.058, 0.04, gold, coat("#d8c4a4", 0.02), shape="round", tilt=30, turn_=14, lean=0, cup=1.4, hair=0.8, thick=0.014)
    whiskers(b, (0.05, -0.056, 0.14), 0.12, count=6)
    eyes(b, 0.053, 0.02, 0.0215, side=16, iris="#b8842c", pupil=20, ring=62, lid=gold, look=look)
    # The mane grows out of a collar of skin behind the face, and hangs down over the shoulders.
    ruff = m.bone("mane", tuple(b.on_head(0, 0, -0.03)), "head")
    h = m.clay(k=0.05, detail=110, tris=3600, joint=0.02)
    mid = b.on_head(0, -0.01, -0.06)
    h.ball(ruff, tuple(mid), (0.152, 0.15, 0.09), mane)
    h.ball(ruff, tuple(b.on_head(0, 0.07, -0.02)), (0.09, 0.055, 0.07), mane)
    bib = m.bone("bib", (0, 0.58, 0.02), "body")
    h.limb(bib, (0, 0.6, 0.0), (0, 0.45, 0.06), 0.15, 0.11, dark, k=0.06)
    h.patch(lambda p: 0.128 - np.hypot(p[:, 0], p[:, 1] - mid[1]) + 0.02 * noise(p, 12, 2), dark, on=ruff)
    h.cut(lambda p: d_ball(p, tuple(b.on_head(0, -0.01, 0.1)), (0.102, 0.1, 0.13)), 0.012)
    m.comb(ruff, lambda p: (p - mid) * vec((1, 1, 0.3)) + vec((0, -0.075, -0.06)))
    m.comb(bib, (0, -1, 0.05))
    tuft = coat("#4c2a14", 0.07)
    t = tail(b, [(0, 0.07, -0.22), (0.18, 0.04, -0.3), (0.34, 0.05, -0.16), (0.36, 0.09, 0.0)], [0.026, 0.021, 0.018], gold)
    m.clays[-1].ball(t[1], (0.36, 0.1, 0.03), (0.03, 0.034, 0.042), tuft, k=0.01)
    return b


@toy
def lion_sleep() -> Model:
    b = _lion("lion-sleep", ("shut", "shut"), 9, 0, 0)
    m = b.m
    for which, side in (("a", 6), ("b", -6)):
        curl(m, which, side=side, drop=0.44, ahead=0.16)
        m.pose(which, torso=dict(s=(1.2, 0.68 if which == "b" else 0.6, 1.25)), bib=dict(t=(0, -0.31, 0.02), s=(1.1, 0.62, 1.1)))
    return m


@toy
def lion_roar() -> Model:
    b = _lion("lion-roar", ("cross", "cross"), 34)
    b.m.pose("a", head=(6, 0, 0))
    b.m.pose("b", head=(-14, 0, 0), mane=dict(s=(1.12, 1.12, 1.1)), body=dict(s=(1.03, 1.05, 1.03)), armR=(-40, 0, -20))
    return b.m


@toy
def lion_laugh() -> Model:
    b = _lion("lion-laugh", ("soft", "shut"), 24, 6)
    b.m.pose("b", head=(-14, 0, 8), armL=(-46, 0, -16), armR=(-46, 0, 16), body=(0, 0, -4))
    return b.m


@toy
def lion_net() -> Model:
    b = _lion("lion-net", ("sad", "worry"), 14)
    m = b.m
    rope = Mat("#a08858", rough=0.95, fuzz=0.1, stuff="thatch")
    net = m.bone("net", (0, 1.02, 0), "body")

    def drape(a: float, t: float) -> tuple[float, float, float]:
        r = 0.08 + 0.46 * t**0.62 + 0.02 * math.sin(a * 5 + t * 4)
        y = 1.12 - 1.11 * t**1.8
        return math.sin(a) * r * 1.02, max(y, 0.012), math.cos(a) * r + 0.03

    n = 18
    for way in (-1, 1):
        for i in range(n):
            a0 = i * 2 * math.pi / n
            m.solid(net, rope, rod([drape(a0 + way * t * 1.35, t) for t in np.linspace(0, 1, 11)], 0.0068, 5, 18))
    for i in range(n):  # A knot wherever two ropes cross.
        for j in range(1, 8):
            t = j / 8.6
            for shift in (0, 1):
                a0 = i * 2 * math.pi / n + math.pi / n * (j % 2)
                if shift == 0:
                    m.solid(net, rope, sphere(0.0115, 5).moved(drape(a0, t)))
    m.solid(net, rope, rod([drape(a, 1.0) for a in np.linspace(0, 2 * math.pi, 25)], 0.0125, 8, 60))
    m.pose("a", head=(8, 0, -4))
    m.pose("b", head=(-6, 0, 8), armR=(-34, 0, -14), net=dict(s=(1.03, 1.02, 1.03)))
    return m


def _grey_mouse(name: str, look: tuple[str, str]) -> Build:
    grey, pink = coat("#7c7672", 0.024), hide("#cc9c8c", 0.55)
    b = upright(name, grey, under=coat("#d4ccc0", 0.024), head_y=0.76, plump=1.0, shoulders=0.08, arm_r=(0.028, 0.017), leg_r=(0.052, 0.02), hand=pink, foot=pink, size=0.028, foot_size=0.028, foot_long=1.9, claws=None)
    mousey(b, grey, look, (0, 0.755, 0.03), ((0, 0.6, 0), 0.064, 0.05), big=1.12)
    tail(b, [(0, 0.34, -0.08), (0.1, 0.12, -0.24), (0.26, 0.03, -0.32), (0.4, 0.09, -0.26), (0.46, 0.2, -0.22)], [0.0155, 0.012, 0.0095, 0.0075, 0.003], hide("#c09080", 0.55), steps=26)
    scarf(b.m, 0.65, 0.062, WOOLLEN)
    return b


@toy
def mouse_run() -> Model:
    b = _grey_mouse("mouse-run", ("open", "wide"))
    m = b.m
    m.yaw = 60
    m.pose("a", body=(20, 0, 0), head=(-14, 0, 0), legL=(-46, 0, 0), legR=(40, 0, 0), armL=(44, 0, 10), armR=(-56, 0, -10))
    m.pose("b", body=dict(t=(0, 0.05, 0)), armL=(0, 0, 88), armR=(0, 0, -88), legL=(-30, 0, 0), legR=(30, 0, 0), head=(-10, 0, 0))
    m.traits["runs"] = 1
    return m


@toy
def mouse_plead() -> Model:
    b = _grey_mouse("mouse-plead", ("worry", "wide"))
    b.m.pose("a", armL=(-92, 0, -42), armR=(-92, 0, 42), head=(-10, 0, 5))
    b.m.pose("b", armL=(0, 0, 88), armR=(-30, 0, 20), head=(-8, 0, -6))
    return b.m


@toy
def mouse_nibble() -> Model:
    b = _grey_mouse("mouse-nibble", ("soft", "wide"))
    m = b.m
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
    m.pose("a", armL=(-86, 0, -20), armR=(-92, 0, 34), head=(4, 8, 0))
    m.pose("b", armL=(0, 0, 88), armR=(0, 0, -88), head=(-8, 0, 0))
    return m


@toy
def lion_friends() -> Model:
    b = _lion("lion-friends", ("soft", "open"), 16)
    m = b.m
    # The mouse sits between his ears.
    grey, pink = coat("#7c7672", 0.014), hide("#cc9c8c", 0.55)
    pal = m.bone("pal", (0, 0.88, 0.08), "head")
    c = m.clay(k=0.02, detail=110, tris=3200, joint=0.012)
    c.ball(pal, (0, 0.935, 0.06), (0.05, 0.054, 0.052), grey)
    c.ball(pal, (0, 0.985, 0.075), (0.036, 0.04, 0.034), grey)
    small = Build(m, c, vec((0, 1.035, 0.095)), turn((8, 0, 0)))
    c.ball(pal, (0, 1.035, 0.095), (0.036, 0.034, 0.042), grey, (8, 0, 0))
    c.limb(pal, small.on_head(0, -0.004, 0.02), small.on_head(0, -0.011, 0.066), 0.024, 0.0085, grey)
    m.comb(pal, (0, -0.5, -1))
    for s, t in LR:
        at = small.on_head(s * 0.032, 0.036, -0.016)
        m.solid(pal, hide("#b88c7c", 0.6), sphere((0.029, 0.029, 0.0035), 20).moved(at, (0, s * 20, s * -20)))
        m.solid(pal, hide("#cc9c8c", 0.55), sphere((0.024, 0.024, 0.003), 18).moved(at + vec((0, 0, 0.0025)), (0, s * 20, s * -20)))
        a = m.bone(f"paw{t}", (s * 0.03, 0.99, 0.085), pal)
        m.solid(a, pink, rod([(s * 0.03, 0.985, 0.095), (s * 0.045, 0.96, 0.125)], [0.0085, 0.0062], 8, 4), sphere((0.0085, 0.0062, 0.0105), 10).moved((s * 0.046, 0.956, 0.131)))
        e = small.on_head(s * 0.0195, 0.008, 0.03)
        m.solid(pal, Mat("#0c0806", rough=0.05, fuzz=0), sphere(0.0092, 14).moved(e))
        m.solid(pal, GLINT, sphere(0.0018, 6).moved(e + vec((-0.002, 0.004, 0.0085))))
    m.solid(pal, PINK_NOSE, sphere((0.0062, 0.005, 0.005), 10).moved(small.on_head(0, -0.007, 0.074)))
    s_ = m.clay(k=0.004, detail=60, tris=620, joint=0.01)
    s_.ring(pal, (0, 1.0, 0.082), 0.034, 0.0105, WOOLLEN, rot=(12, 0, 0))
    m.pose("b", armL=(-60, 0, 26), armR=(-60, 0, -26), head=(-6, 0, 0), pawL=(0, 0, 60), pawR=(0, 0, -60))
    return m


@toy
def meerkat() -> Model:
    tan, dark = coat("#a88254", 0.022), coat("#4c382a", 0.018)
    b = upright("meerkat", tan, under=coat("#d4c0a0", 0.024), head_y=0.82, plump=0.8, shoulders=0.062, arm_r=(0.026, 0.017), leg_r=(0.044, 0.02), size=0.026, foot_size=0.026, foot_long=1.7)
    m, c = b.m, b.c
    c.limb("torso", (0, 0.42, 0), (0, 0.68, 0.0), 0.082, 0.058, tan)
    head(b, (0, 0.83, 0.025), 6, (0.058, 0.055, 0.064), (0.122, 0.022, 0.034, 0.0165), tan, wide=1.12, cheek=0.026, neck=((0, 0.64, 0), 0.054, 0.045), k=0.03)
    jaw(b, (0, -0.036, 0.02), (0, -0.041, 0.09), (0.0195, 0.0115), coat("#d4c0a0", 0.018), open_=18)
    lips(b, -0.033, 0.024, 0.05, smile=0.3)
    nosepad(b, (0, -0.014, 0), (0.0125, 0.0095, 0.0095))
    for s in (-1, 1):
        c.patch(lambda p, s=s: d_ball(p, tuple(b.on_head(s * 0.032, 0.008, 0.045)), (0.0235, 0.0195, 0.04)) + 0.002 * noise(p, 60, 2), dark, on="head")
    c.patch(lambda p: np.maximum(np.maximum(np.abs(((p[:, 1] + 0.02 * noise(p, 9, 3)) / 0.05) % 1 - 0.5) * 0.05 - 0.0055, p[:, 2] + 0.02), 0.4 - p[:, 1]), dark, on="torso")
    ear(b, (0.05, 0.012, -0.018), 0.036, 0.021, dark, None, shape="round", tilt=62, turn_=10, lean=0, cup=0.8, hair=0.6, thick=0.0075)
    tail(b, [(0, 0.34, -0.06), (0.04, 0.16, -0.15), (0.14, 0.03, -0.24), (0.3, 0.02, -0.26)], [0.026, 0.0195, 0.015, 0.0075], [tan, tan, tan, dark])
    eyes(b, 0.029, 0.009, 0.0145, side=22, iris="#3c2414", white="#24160c", pupil=34, ring=72, lid=dark, look=("open", "wide"))
    for s, t in LR:
        m.pose("a", **{f"arm{t}": (-34, 0, s * -30)})
        m.pose("b", **{f"arm{t}": dict(r=(-128, 0, s * -30), t=(0, 0.03, 0.02))})
    m.pose("b", head=(12, 0, 0), body=dict(s=(1.02, 0.94, 1.02)))
    return m


# --- the wolf, and the dogs ----------------------------------------------------------------------


@toy
def wolf() -> Model:
    grey, pale, dark = coat("#6c6862", 0.05), coat("#cfc6b8", 0.05), coat("#34302e", 0.055)
    b = quad("wolf", grey, high=0.62, long=0.235, chest=(0.115, 0.15, 0.135), rump=(0.11, 0.13, 0.14), waist=0.08, stance=(0.58, 0.62), front=(0.06, 0.04, 0.026, 0.024), back=(0.082, 0.044, 0.025, 0.023), size=0.038, yaw=42)
    m, c = b.m, b.c
    head(b, (0, 0.74, 0.42), 12, (0.09, 0.08, 0.1), (0.212, 0.036, 0.05, 0.028), grey, wide=1.18, cheek=0.045, brow=0.018, neck=((0, 0.52, 0.22), 0.115, 0.095), k=0.04)
    jaw(b, (0, -0.058, 0.035), (0, -0.066, 0.17), (0.032, 0.0195), pale, open_=20, teeth=0.02)
    fangs(b, 0.02, -0.055, 0.186, 0.024)
    lips(b, -0.056, 0.044, 0.06, smile=0.3)
    nosepad(b, (0, -0.018, 0), (0.0215, 0.016, 0.016))
    to = np.linalg.inv(b.tilt)
    q = lambda p: (p - b.skull) @ to.T  # noqa: E731
    c.patch(lambda p: np.maximum(q(p)[:, 1] + 0.03 + 0.16 * np.clip(q(p)[:, 2], 0, 1) - 0.22 * np.abs(p[:, 0]) + 0.008 * noise(p, 26, 2), -0.03 - q(p)[:, 2]), pale, on="head")
    c.patch(lambda p: p[:, 1] - 0.42 - 0.05 * noise(p, 7, 3), pale, on="torso")
    c.patch(lambda p: 0.55 - p[:, 1] + 0.05 * noise(p, 8, 5) - 0.0 * p[:, 2] + 0.5 * np.abs(p[:, 0]), dark, on="torso")
    for t in ("FL", "FR", "BL", "BR"):
        c.patch(lambda p: p[:, 1] - 0.2 - 0.03 * noise(p, 12, 2), pale, on=f"leg{t}")
    ear(b, (0.052, 0.056, -0.02), 0.1, 0.042, grey, coat("#b0a494", 0.02), shape="pointed", tilt=13, turn_=18, lean=-4, cup=0.9, tip=dark, hair=0.6)
    tail(b, [(0, 0.55, -0.34), (0, 0.42, -0.46), (0, 0.24, -0.5), (0, 0.14, -0.48)], [0.032, 0.046, 0.044, 0.014], [coat("#6c6862", 0.08), coat("#6c6862", 0.08), dark])
    c.trim((0, 0.55, 0.26), 0.12, 1.7, 0.1)
    eyes(b, 0.044, 0.016, 0.0185, side=22, iris="#c8962c", pupil=20, ring=64, lid=grey, look=("cross", "shut"))
    m.pose("a", head=dict(t=(0, -0.06, 0.02), r=(6, 0, 0)), body=(3, 0, 0))
    m.pose("b", body=dict(r=(-14, 0, 0), t=(0, 0.02, 0)), head=(-52, 0, 0), legBL=(12, 0, 0), legBR=(12, 0, 0), legFL=(14, 0, 0), legFR=(14, 0, 0), tail1=(24, 0, 0))
    return m


@toy
def sheepdog() -> Model:
    white, black = coat("#e8e2d6", 0.055), coat("#201c1c", 0.055)
    b = sitter("sheepdog", white, high=0.5, plump=0.98, front=(0.046, 0.032), size=0.043, chest=1.1)
    m, c = b.m, b.c
    head(b, (0, 0.715, 0.13), 8, (0.092, 0.084, 0.096), (0.182, 0.034, 0.048, 0.032), white, wide=1.2, cheek=0.045, neck=((0, 0.46, 0.05), 0.095, 0.08))
    jaw(b, (0, -0.062, 0.03), (0, -0.07, 0.14), (0.032, 0.0215), white, open_=22, shut=7)
    lips(b, -0.058, 0.052, 0.05, smile=0.35, split=0.02)
    nosepad(b, (0, -0.014, 0), (0.0235, 0.017, 0.0165))
    c.patch(lambda p: 0.02 + 0.12 * np.clip(p[:, 2] - 0.14, 0, 1) - np.abs(p[:, 0]) + 0.006 * noise(p, 26, 3) + 1.2 * np.clip(b.on_head(0, -0.03, 0.05)[1] - p[:, 1], 0, 1) + 1.2 * np.clip(p[:, 2] - 0.2, 0, 1), black, on="head")
    c.patch(lambda p: p[:, 2] + 0.03 + 0.05 * noise(p, 7, 3) - 0.2 * (p[:, 1] - 0.2), black, on=("torso", "legL", "legR"))
    c.trim((0, 0.42, 0.16), 0.1, 1.4, 0.08)
    # Ears that stand up, and then change their minds.
    for s, t in LR:
        root = b.on_head(s * 0.066, 0.062, -0.01)
        e = m.bone(f"ear{t}", root, "head")
        k = m.clay(k=0.012, detail=56, tris=800, joint=0.006)
        for i, (x, y, z, w) in enumerate(((0.0, 0.0, 0.0, 0.036), (0.008, 0.03, 0.004, 0.034), (0.016, 0.054, 0.012, 0.028), (0.022, 0.056, 0.034, 0.022), (0.026, 0.036, 0.048, 0.013))):
            k.ball(e, tuple(root + vec((s * x, y, z))), (w, 0.021, 0.01 + 0.006 * (i > 2)), coat("#201c1c", 0.03))
        m.comb(e, (s * 0.3, -0.3, 0.6))
    eyes(b, 0.044, 0.014, 0.0205, side=20, iris="#6c4420", pupil=28, lid=black, look=("open", "wide"))
    tail(b, [(0, 0.09, -0.22), (0.08, 0.1, -0.35), (0.16, 0.2, -0.42)], [0.032, 0.036, 0.013], [coat("#201c1c", 0.085), coat("#201c1c", 0.085), coat("#e8e2d6", 0.085)])
    m.pose("b", head=(-14, 0, 9), armL=(-60, 0, 12), earL=(-10, 0, 14), earR=(-10, 0, -14), tail1=(0, 0, 40))
    return m


@toy
def dalmatian() -> Model:
    white, black = coat("#eee8de", 0.013), coat("#1c181a", 0.013)
    b = sitter("dalmatian", white, high=0.52, plump=0.92, front=(0.048, 0.032), size=0.044, chest=1.05)
    m, c = b.m, b.c
    head(b, (0, 0.745, 0.13), 8, (0.086, 0.084, 0.094), (0.19, 0.036, 0.05, 0.034), white, wide=1.24, cheek=0.04, neck=((0, 0.48, 0.05), 0.085, 0.07))
    jaw(b, (0, -0.066, 0.03), (0, -0.074, 0.146), (0.033, 0.0225), white, wide=1.1, open_=22)
    lips(b, -0.06, 0.054, 0.05, smile=0.35, split=0.02)
    nosepad(b, (0, -0.014, 0), (0.025, 0.018, 0.017))
    droopy(b, (0.07, 0.052, -0.014), 0.13, 0.055, black)
    r = np.random.default_rng(7)
    spots, seen = [], 0
    while len(spots) < 62 and seen < 4000:
        seen += 1
        d = unit(r.normal(size=3))
        try:
            p, _ = c.hit(vec((0, 0.36, 0.0)) + d * 1.6, -d)
        except ValueError:
            continue
        q = r.uniform(0.008, 0.021)
        if all(np.linalg.norm(p - o) > (q + w) * 1.35 for o, w in spots):
            spots.append((p, q))
    centres, sizes = np.array([p for p, _ in spots]), np.array([q for _, q in spots])
    blotch = lambda p: np.min(np.linalg.norm(p[:, None] - centres[None], axis=2) - sizes, axis=1) + 0.006 * noise(p, 40, 3)  # noqa: E731
    c.patch(blotch, black)
    for k in m.clays[1:3]:
        for i in range(8):
            y, a = 0.05 + 0.04 * i, i * 2.4
            x0 = 0.062 * (1 if k is m.clays[1] else -1)
            k.spot((x0 + math.cos(a) * 0.04, y, 0.14 + math.sin(a) * 0.04), r.uniform(0.009, 0.016), black)
    tail(b, [(0, 0.09, -0.22), (0.07, 0.08, -0.34), (0.16, 0.15, -0.42)], [0.022, 0.016, 0.006], white)
    collar = m.clay(k=0.004, detail=60, tris=700, joint=0.01)
    collar.ring("body", (0, 0.575, 0.066), 0.092, 0.0105, hidebound("#8c1c18"), rot=(16, 0, 0))
    m.solid("body", GOLD, sphere((0.0205, 0.0205, 0.005), 18).moved((0, 0.527, 0.162), (-10, 0, 0)), ring(0.0085, 0.002, 12, 6, "z").moved((0, 0.55, 0.16)))
    eyes(b, 0.043, 0.014, 0.0205, side=20, iris="#4c2c14", pupil=30, lid=white, look=("open", "wide"))
    m.pose("b", head=(-14, 0, 9), armL=(-40, 0, 14), armR=(-40, 0, -14), body=(-6, 0, 0), earL=(0, 0, 18), earR=(0, 0, -18), tail1=(0, 0, 40))
    return m
