"""Farm animals, and the sun they are trying to wake."""
from kinds import *  # noqa: F403
from workshop import toy

INNER = hide("#c89080", 0.6)


@toy
def cow() -> Model:
    white, brown, pink = coat("#e8ddcc", 0.018), coat("#6c3a20", 0.018), Mat("#c49a88", rough=0.4, fuzz=0, stuff="skin")
    b = quad("cow", white, high=0.7, long=0.3, chest=(0.17, 0.2, 0.17), rump=(0.165, 0.185, 0.17), belly=0.07, stance=(0.62, 0.62), front=(0.075, 0.054, 0.036, 0.031), back=(0.1, 0.062, 0.037, 0.031), foot="hoof", size=0.04, yaw=38)
    m, c = b.m, b.c
    head(b, (0, 0.78, 0.54), 34, (0.078, 0.078, 0.1), (0.235, 0.035, 0.062, 0.055), white, snout=white, wide=1.42, cheek=0.05, neck=((0, 0.6, 0.36), 0.115, 0.078))
    c.ball("head", tuple(b.on_head(0, -0.035, 0.2)), (0.068, 0.05, 0.036), pink, (34, 0, 0), k=0.03)
    c.trim(tuple(b.on_head(0, -0.035, 0.2)), 0.07, 0.0, 0.02)
    jaw(b, (0, -0.075, 0.04), (0, -0.088, 0.175), (0.04, 0.034), white, wide=1.4, open_=15)
    lips(b, -0.066, 0.075, 0.08, smile=0.2, mat=Mat("#5c3c34", rough=0.5, fuzz=0))
    for s in (-1, 1):
        p, n = c.hit(b.on_head(s * 0.034, -0.026, 1.2), -(b.tilt @ vec((0, 0, 1))))
        m.solid("head", Mat("#5c3830", rough=0.4, fuzz=0), sphere((0.009, 0.014, 0.006), 10).moved(p, facing(n) @ turn((0, 0, s * 35))))
        m.solid("head", horn("#cdbf9e", 0.42), rod([b.on_head(s * 0.058, 0.052, -0.045), b.on_head(s * 0.115, 0.075, -0.035), b.on_head(s * 0.135, 0.12, -0.0)], [0.02, 0.015, 0.003], 12, 9))
        for z in (-0.18, -0.25):  # Teats.
            m.solid("torso", pink, rod([(s * 0.032, 0.29, z), (s * 0.034, 0.25, z)], [0.012, 0.008], 8, 3))
    c.ball("torso", (0, 0.345, -0.21), (0.085, 0.07, 0.09), pink, k=0.03)
    c.trim((0, 0.33, -0.21), 0.09, 0.0, 0.02)
    ear(b, (0.066, 0.034, -0.05), 0.12, 0.05, brown, INNER, shape="leaf", tilt=78, turn_=16, lean=0, hair=1.0)
    t = tail(b, [(0, 0.66, -0.46), (0, 0.56, -0.52), (0, 0.32, -0.53)], [0.02, 0.013, 0.012], white)
    m.clays[-1].ball(t[1], (0, 0.27, -0.53), (0.024, 0.06, 0.024), coat("#4c2a18", 0.05), k=0.01)
    for at, r, on in (((0.15, 0.66, 0.02), (0.13, 0.11, 0.13), "torso"), ((-0.16, 0.6, -0.14), (0.12, 0.16, 0.17), "torso"), ((-0.13, 0.7, 0.24), (0.1, 0.1, 0.1), "torso"), ((0.15, 0.55, -0.36), (0.1, 0.17, 0.1), None), ((0.15, 0.5, 0.3), (0.08, 0.14, 0.09), None)):
        c.patch(lambda p, at=at, r=r: d_ball(p, at, r) + 0.035 * noise(p, 9, 4), brown, on=on)
    for s in (-1, 1):
        c.patch(lambda p, s=s: d_ball(p, tuple(b.on_head(s * 0.085, 0.02, 0.0)), (0.062, 0.12, 0.13)) + 0.01 * noise(p, 14, 2), brown, on="head")
    eyes(b, 0.062, 0.012, 0.0235, side=58, iris="#2a180e", pupil=34, lid=brown, look=("soft", "open"))
    m.comb("head", lambda p: p - b.on_head(0, 0, 0.6))
    m.pose("b", head=(-24, 0, 6), earL=(0, 0, 14), earR=(0, 0, -14), tail1=(0, 0, 24))
    return m


@toy
def pig() -> Model:
    skin, pink = hide("#d8a494", 0.55, 0.012), Mat("#c88478", rough=0.42, fuzz=0, stuff="skin")
    b = quad("pig", skin, high=0.6, long=0.24, chest=(0.17, 0.19, 0.17), rump=(0.185, 0.2, 0.18), belly=0.05, sag=0.02, stance=(0.62, 0.58), front=(0.07, 0.052, 0.04, 0.034), back=(0.095, 0.06, 0.04, 0.034), foot="hoof", size=0.036, foot_mat=horn("#7c6458", 0.55), yaw=34)
    m, c = b.m, b.c
    head(b, (0, 0.5, 0.42), 22, (0.108, 0.108, 0.112), (0.205, 0.028, 0.085, 0.047), skin, wide=1.12, cheek=0.07, neck=((0, 0.45, 0.26), 0.15, 0.11), k=0.05)
    e = b.on_head(0, -0.028, 0.196)
    c.disc("head", tuple(e), 0.053, 0.019, 0.012, pink, rot=tuple(angles(b.tilt @ turn((90, 0, 0)))), k=0.016)
    for s in (-1, 1):
        p, n = c.hit(b.on_head(s * 0.019, -0.026, 1.2), -(b.tilt @ vec((0, 0, 1))))
        m.solid("head", Mat("#5c2c28", rough=0.5, fuzz=0), sphere((0.0088, 0.0125, 0.005), 10).moved(p, facing(n)))
    jaw(b, (0, -0.08, 0.03), (0, -0.082, 0.135), (0.046, 0.03), skin, wide=1.2, open_=20)
    lips(b, -0.068, 0.066, 0.06, smile=0.5, mat=Mat("#8c4c44", rough=0.5, fuzz=0))
    ear(b, (0.066, 0.075, -0.03), 0.145, 0.066, skin, INNER, shape="pointed", tilt=26, turn_=26, lean=42, cup=0.8, hair=0.6)
    tail(b, [(0, 0.5, -0.4), (0.028, 0.53, -0.44), (0.0, 0.565, -0.45), (-0.03, 0.535, -0.455), (0.0, 0.5, -0.475), (0.028, 0.52, -0.5)], [0.017, 0.014, 0.012, 0.011, 0.01, 0.006], skin, steps=22)
    eyes(b, 0.068, 0.036, 0.0185, side=34, iris="#4c3220", white="#cdbcac", pupil=26, ring=52, lid=skin, rim=Mat("#6c3c34", rough=0.5, fuzz=0), look=("soft", "open"))
    m.pose("b", head=(-20, 0, -7), earL=(0, 0, -16), earR=(0, 0, 16))
    return m


def _sheep(name: str, fleece: Mat, face: Mat, small: bool = False) -> Build:
    k = 0.8 if small else 1.0
    b = quad(name, face, high=0.6, long=0.21 * k, chest=(0.12, 0.13, 0.12), rump=(0.12, 0.13, 0.12), stance=(0.64, 0.64), front=(0.05, 0.036, 0.024, 0.02), back=(0.06, 0.04, 0.025, 0.02), foot="hoof", size=0.027, yaw=36)
    m, c = b.m, b.c
    thick = 1.0 if small else 1.22
    f = m.clay(k=0.05, detail=108, tris=4200, joint=0.02)
    for x, y, z, rx, ry, rz in ((0, 0.49, 0.1 * k, 0.158, 0.158, 0.16), (0, 0.49, -0.12 * k, 0.165, 0.162, 0.17), (0, 0.44, 0, 0.158, 0.13, 0.2 * k), (0, 0.58, 0.26 * k, 0.092, 0.12, 0.09)):
        f.ball("torso" if y < 0.55 else "head", (x, y, z), (rx * thick * k ** 0.5, ry * thick * k ** 0.5, rz * thick), fleece)
    f.weather(0.034, 8, 3, 3)
    head(b, (0, 0.72, 0.36 * k + 0.02), 26, (0.062, 0.064, 0.074) if not small else (0.066, 0.068, 0.072), (0.158 if not small else 0.13, 0.026, 0.05, 0.029), face, wide=1.15, neck=((0, 0.55, 0.22 * k), 0.08, 0.056))
    if not small:
        top = m.clay(k=0.03, detail=60, tris=900, joint=0.01)
        top.ball("head", tuple(b.on_head(0, 0.055, -0.035)), (0.062, 0.042, 0.062), fleece)
        top.weather(0.014, 18, 5)
    jaw(b, (0, -0.052, 0.02), (0, -0.057, 0.108 if not small else 0.09), (0.027, 0.018), face, open_=19)
    lips(b, -0.046, 0.036, 0.05, smile=0.3, split=0.02)
    nosepad(b, (0, -0.02, 0), (0.0155, 0.011, 0.01), PINK_NOSE if small else NOSE)
    ear(b, (0.054, 0.028, -0.028), 0.1, 0.034, face, INNER, shape="leaf", tilt=84, turn_=10, lean=0, hair=1)
    t = tail(b, [(0, 0.55, -0.32 * k - 0.05), (0, 0.48, -0.38 * k - 0.05), (0, 0.38, -0.37 * k - 0.05)], [0.036, 0.034, 0.022], fleece)
    del t
    eyes(b, 0.044, 0.014, 0.0172, side=52, iris="#5c4420" if not small else "#2c1c10", pupil=30, lid=face, look=("soft", "open"))
    return b


@toy
def sheep() -> Model:
    b = _sheep("sheep", wool("#ddd0b4", 0.034), coat("#3a322c", 0.012))
    b.m.pose("b", head=(-24, 0, 5), earL=(0, 0, 10), earR=(0, 0, -10), tail1=(0, 0, 20))
    return b.m


@toy
def lamb() -> Model:
    b = _sheep("lamb", wool("#efe6d4", 0.03), coat("#e6d8c4", 0.013), small=True)
    b.m.pose("b", body=dict(r=(-16, 0, 0), t=(0, 0.06, 0)), legFL=(-46, 0, 0), legFR=(-30, 0, 0), legBL=(20, 0, 0), legBR=(20, 0, 0), head=(-8, 0, 8))
    return b.m


@toy
def horse() -> Model:
    bay, black, white = coat("#7c4420", 0.013), coat("#1e1614", 0.012), coat("#e6dccb", 0.013)
    b = quad("horse", bay, high=0.68, long=0.29, chest=(0.125, 0.15, 0.15), rump=(0.135, 0.15, 0.165), belly=0.02, stance=(0.62, 0.62), front=(0.066, 0.044, 0.028, 0.023), back=(0.095, 0.052, 0.03, 0.023), foot="horse", size=0.034, yaw=44)
    m, c = b.m, b.c
    head(b, (0, 0.99, 0.5), 46, (0.052, 0.062, 0.078), (0.232, 0.026, 0.05, 0.033), bay, wide=1.1, cheek=0.042, neck=((0, 0.6, 0.3), 0.118, 0.06))
    jaw(b, (0, -0.066, 0.02), (0, -0.064, 0.182), (0.036, 0.022), bay, wide=1.05, open_=14)
    lips(b, -0.05, 0.034, 0.13, smile=0.15)
    for s in (-1, 1):
        p, n = c.hit(b.on_head(s * 0.0255, -0.016, 1.2), -(b.tilt @ vec((0, 0, 1))))
        m.solid("head", Mat("#1c1210", rough=0.5, fuzz=0), sphere((0.0078, 0.0125, 0.005), 10).moved(p, facing(n) @ turn((0, 0, s * 24))))
    c.patch(lambda p: d_ball(p, tuple(b.on_head(0, 0.05, 0.1)), (0.017, 0.05, 0.13), (46, 0, 0)) + 0.004 * noise(p, 40, 2), white, on="head")
    c.patch(lambda p: d_ball(p, tuple(b.on_head(0, -0.03, 0.215)), (0.05, 0.05, 0.035)), hide("#5c4840", 0.55), on="head")
    ear(b, (0.028, 0.06, -0.03), 0.085, 0.026, bay, INNER, shape="pointed", tilt=8, turn_=26, lean=-34, hair=1)
    # The mane falls to one side, all the way down the neck.
    strands = m.clay(k=0.02, detail=80, tris=1500, joint=0.02)
    long_ = coat("#1e1614", 0.12)
    crest = curve([b.on_head(0, 0.07, 0.0), b.on_head(0, 0.05, -0.08), (0, 0.9, 0.36), (0, 0.76, 0.22)], 12)
    for i in range(12):
        strands.limb("head" if i < 8 else "torso", tuple(crest[i]), tuple(crest[i + 1]), 0.021, 0.021, long_)
    t = tail(b, [(0, 0.64, -0.46), (0, 0.6, -0.55), (0, 0.42, -0.585)], [0.026, 0.026, 0.016], coat("#1e1614", 0.2), lay=0.5)
    del t
    for leg_ in ("FL", "FR", "BL", "BR"):
        c.patch(lambda p: p[:, 1] - 0.24 - 0.02 * noise(p, 14, 2), black, on=f"leg{leg_}")
    c.patch(lambda p: p[:, 1] - 0.115, white, on="legBL")
    eyes(b, 0.043, 0.012, 0.0205, side=64, iris="#2c1a10", pupil=36, lid=bay, look=("soft", "open"))
    m.comb("head", lambda p: np.where(p[:, 1:2] > 0.72, 1, 1) * np.concatenate([np.full((len(p), 1), 0.55), np.full((len(p), 1), -1.0), np.full((len(p), 1), -0.25)], axis=1))
    m.pose("b", head=(-22, 0, 0), tail1=(-26, 0, 14), legFL=(-34, 0, 0), body=dict(r=(-5, 0, 0)))
    return m


@toy
def dog() -> Model:
    """A beagle."""
    tan, white, black = coat("#a8642c", 0.02), coat("#ece2d2", 0.022), coat("#241c18", 0.02)
    b = sitter("dog", white, high=0.5, plump=0.94, front=(0.05, 0.033), size=0.044, chest=1.05)
    m, c = b.m, b.c
    head(b, (0, 0.72, 0.13), 10, (0.09, 0.086, 0.096), (0.18, 0.034, 0.05, 0.036), tan, snout=white, wide=1.25, cheek=0.045, neck=((0, 0.46, 0.05), 0.09, 0.075))
    jaw(b, (0, -0.066, 0.03), (0, -0.075, 0.137), (0.034, 0.024), white, wide=1.1, open_=22)
    lips(b, -0.062, 0.058, 0.05, smile=0.35, split=0.03)
    nosepad(b, (0, -0.012, 0), (0.025, 0.018, 0.017))
    droopy(b, (0.075, 0.045, -0.01), 0.175, 0.066, coat("#7c4420", 0.018))
    c.patch(lambda p: np.maximum(np.abs(p[:, 0]) - 0.017 - 0.03 * np.clip(b.on_head(0, 0.03, 0.09)[1] - p[:, 1], 0, 1), 0.02 - p[:, 2] + 0.1), white, on="head")
    c.patch(lambda p: p[:, 2] + 0.045 + 0.05 * noise(p, 7, 3) - 0.12 * (p[:, 1] - 0.2), black, on=("torso", "legL", "legR"))
    c.patch(lambda p: d_ball(p, (0, 0.5, -0.04), (0.14, 0.09, 0.12)) + 0.02 * noise(p, 9, 2), black, on="torso")
    tail(b, [(0, 0.1, -0.22), (0.03, 0.16, -0.31), (0.05, 0.28, -0.33)], [0.027, 0.022, 0.009], [black, tan, white])
    eyes(b, 0.045, 0.014, 0.0205, side=20, iris="#4c2c14", pupil=30, lid=tan, look=("open", "wide"))
    m.pose("b", head=(-14, 0, 9), armR=(-64, 0, -14), earL=(0, 0, 16), earR=(0, 0, -16), tail1=(0, 0, 40))
    return m


def moggy(name: str, ginger: Mat, dark: Mat, cream: Mat, iris: str, nose_: Mat, small: bool = False) -> Build:
    """A tabby cat, sitting."""
    b = sitter(name, ginger, under=cream, high=0.47, plump=0.86, front=(0.042, 0.029), paw_mat=cream, size=0.038, chest=0.92)
    m, c = b.m, b.c
    big = 1.14 if small else 1.0
    head(b, (0, 0.675, 0.12), 8, (0.089 * big, 0.079 * big, 0.082 * big), (0.112 * big, 0.03, 0.036, 0.022), ginger, snout=cream, wide=1.7, cheek=0.038 * big, neck=((0, 0.45, 0.05), 0.078, 0.066), k=0.03)
    jaw(b, (0, -0.052, 0.03), (0, -0.057, 0.084 * big), (0.026, 0.017), cream, wide=1.1, open_=26)
    lips(b, -0.046, 0.036, 0.05, smile=0.5, split=0.014)
    nosepad(b, (0, -0.017, 0), (0.0125, 0.0085, 0.008), nose_)
    ear(b, (0.05 * big, 0.052 * big, -0.014), 0.092 * big, 0.042 * big, ginger, INNER, shape="pointed", tilt=17, turn_=18, lean=-2, cup=0.9, hair=0.55)
    stripes = lambda p: np.abs(((p[:, 1] * 15 + 0.55 * noise(p, 6, 2) + 1.3 * np.abs(p[:, 0])) % 1) - 0.5) - 0.13  # noqa: E731
    c.patch(lambda p: np.maximum(stripes(p) * 0.05, np.maximum(0.028 - np.abs(p[:, 0]), p[:, 2] - 0.09)), dark, on=("torso", "legL", "legR"))
    at = b.on_head(0, 0.055 * big, 0.05)
    for x, w in ((0, 0.0052), (-0.021, 0.0045), (0.021, 0.0045), (-0.04, 0.0035), (0.04, 0.0035)):
        c.patch(lambda p, x=x, w=w: np.maximum(np.abs(p[:, 0] - x * (1 + 3 * (p[:, 1] - at[1]))) - w, np.maximum(at[1] - 0.008 - p[:, 1], 0.045 - p[:, 2])), dark, on="head")
    for s in (-1, 1):
        for y in (-0.012, -0.034):
            q = b.on_head(s * 0.088, y, 0.02)
            c.patch(lambda p, q=q, s=s: d_ball(p, tuple(q), (0.05, 0.0055, 0.05), (0, 0, s * 14)), dark, on="head")
    tail(b, [(0.0, 0.06, -0.2), (0.14, 0.045, -0.26), (0.27, 0.05, -0.13), (0.27, 0.06, 0.0)], [0.026, 0.028, 0.027, 0.018], [ginger, dark, ginger, dark, ginger, dark, ginger, dark], steps=24)
    whiskers(b, (0.028, -0.034, 0.1), 0.1)
    eyes(b, 0.039 * big, 0.011, 0.0215 * big, side=15, iris=iris, pupil=25, ring=66, lid=ginger, look=("open", "wide") if not small else ("worry", "wide"))
    return b


@toy
def cat() -> Model:
    b = moggy("cat", coat("#c4702c", 0.03), coat("#8c4414", 0.03), coat("#efe0c8", 0.03), "#8c9a3c", PINK_NOSE)
    b.m.pose("b", head=(-14, 0, -8), tail1=(0, -20, 20), tail2=(0, 0, 40), earL=(0, 0, -8), earR=(0, 0, 8))
    return b.m


SCALY_LEG, YELLOW_BEAK = Mat("#c08c3c", rough=0.5, fuzz=0, stuff="scales"), horn("#c8963c", 0.36)
COMB = Mat("#b0201c", rough=0.42, fuzz=0, stuff="skin")


def _comb(b: Build, points: Sequence[tuple[float, float, float]], wattle: float) -> None:
    c = b.m.clay(k=0.012, detail=60, tris=900, joint=0.006)
    for z, y, r in points:
        c.ball("head", tuple(b.on_head(0, y, z)), (0.0085, r, r * 0.6), COMB)
    for s in (-1, 1):
        c.ball("head", tuple(b.on_head(s * 0.022, -0.075 - wattle * 0.4, 0.062)), (0.0085, wattle, 0.02), COMB)
        # Bare red skin round the eye.
        c.ball("head", tuple(b.on_head(s * 0.052, 0.002, 0.026)), (0.015, 0.026, 0.028), COMB)
        c.cut(lambda p, s=s: d_ball(p, tuple(b.on_head(s * 0.06, 0.01, 0.026)), (0.03, 0.0165, 0.0165)), 0.003)
        c.ball("head", tuple(b.on_head(s * 0.064, -0.034, -0.008)), (0.008, 0.017, 0.012), Mat("#e0c8b0", rough=0.6, fuzz=0, stuff="skin"))


@toy
def hen() -> Model:
    rust, dark, gold = plume("#8c4a22", 0.034), quill("#5c2c16"), plume("#b8743a", 0.034)
    b = bird("hen", rust, body=(0.17, 0.18, 0.225), body_at=(0, 0.36, -0.02), lean=16, breast=gold, neck=(0.105, 0.06), head_at=(0, 0.72, 0.15), skull=0.066, wing=(dark, quill("#6c3a1e"), quill("#4a2412")), wing_long=0.32, legs=SCALY_LEG, toe=0.085, thigh=gold, cover=rust)
    m = b.m
    _comb(b, ((0.05, 0.075, 0.022), (0.024, 0.086, 0.027), (-0.004, 0.084, 0.026), (-0.03, 0.072, 0.02)), 0.026)
    beak(b, 0.056, 0.021, 0.021, YELLOW_BEAK, y=-0.008)
    t = m.bone("tail1", (0, 0.44, -0.2), "body")
    u = np.linspace(-1, 1, 12)
    feathers(m, t, np.stack([(q * 0.035, 0.45, -0.19) for q in u]), np.stack([(q * 0.42, 0.85 - 0.25 * abs(q), -0.85) for q in u]), 0.23 - 0.03 * np.abs(u), 0.03, [dark, quill("#6c3a1e")], np.stack([(q, 0.4, 0.6) for q in u]), -0.1)
    eyes(b, 0.008, 0.01, 0.0155, side=62, iris="#b8641c", white="#8c4a1c", pupil=30, ring=66, lid=COMB, rim=Mat("#5c1814", rough=0.5, fuzz=0), look=("open", "wide"))
    crow_out(m, 62)
    return m


@toy
def rooster() -> Model:
    fire, hackle, green = plume("#8a3014", 0.034), plume("#d08a2c", 0.06), Mat("#123c30", rough=0.26, metal=0.35, fuzz=0, stuff="feather")
    b = bird("rooster", fire, body=(0.145, 0.165, 0.215), body_at=(0, 0.42, -0.02), lean=30, breast=plume("#241c1c", 0.03), neck=(0.1, 0.054), head_at=(0, 0.84, 0.17), skull=0.062, wing=(quill("#7c2c14"), quill("#a84c1c"), quill("#5c200f")), wing_long=0.32, legs=SCALY_LEG, leg_r=0.0135, toe=0.092, thigh=plume("#241c1c", 0.03), hood=hackle, cover=fire)
    m = b.m
    _comb(b, ((0.056, 0.082, 0.034), (0.03, 0.1, 0.042), (0.0, 0.105, 0.044), (-0.03, 0.095, 0.04), (-0.056, 0.076, 0.03)), 0.044)
    beak(b, 0.058, 0.022, 0.021, YELLOW_BEAK, y=-0.008, open_=30)
    t = m.bone("tail1", (0, 0.5, -0.2), "body")
    g = np.random.default_rng(3)
    for i in range(20):  # Sickle feathers arch up and over.
        q = (i - 9.5) / 9.5
        up, back = 0.36 - 0.1 * abs(q) + g.normal(0, 0.015), 0.27 + g.normal(0, 0.03)
        path = curve([(q * 0.03, 0.49, -0.18), (q * 0.07, 0.52 + up * 0.75, -0.24 - back * 0.25), (q * 0.12, 0.54 + up * 0.88, -0.24 - back * 0.8), (q * 0.15, 0.48 + up * 0.32, -0.24 - back * 1.25)], 11)
        way = unit(np.gradient(path, axis=0))
        side = unit(np.cross(way, vec((0, 1, 0.4))))
        wide = 0.021 * np.sin(np.linspace(0.14, 0.97, 12) ** 0.8 * np.pi) ** 0.6
        v = np.concatenate([path - side * wide[:, None], path + np.cross(side, way) * 0.003, path + side * wide[:, None]])
        n = np.tile(unit(np.cross(side, way)), (3, 1))
        f_ = np.array([(a * 12 + j, (a + 1) * 12 + j, a * 12 + j + 1) for a in range(2) for j in range(11)] + [(a * 12 + j + 1, (a + 1) * 12 + j, (a + 1) * 12 + j + 1) for a in range(2) for j in range(11)])
        m.solid(t, (green, Mat("#1c2c40", rough=0.26, metal=0.35, fuzz=0, stuff="feather"), green, quill("#8a3414"))[i % 4], Solid(v.astype(F), n.astype(F), f_))
    eyes(b, 0.007, 0.01, 0.0155, side=62, iris="#c86c1c", white="#8c4a1c", pupil=30, ring=66, lid=COMB, rim=Mat("#5c1814", rough=0.5, fuzz=0), look=("open", "wide"))
    crow_out(m, 56, -34)
    return m


def fluffy(name: str, down: Mat, *, bill: Mat, feet: Mat, webbed: bool = False, flat: float = 0.0, long: float = 0.034, wide: float = 0.017) -> Build:
    """A chick or a duckling, a few days old: two balls of down on large feet."""
    m = Model(name, yaw=36)
    trunk = m.bone("body", (0, 0.36, 0))
    torso = m.bone("torso", (0, 0.32, 0), trunk)
    m.bone("head", (0, 0.58, 0.05), trunk)
    c = m.clay(k=0.07, detail=96, tris=4200, joint=0.02)
    b = Build(m, c, vec((0, 0.74, 0.11)), np.eye(3, dtype=F))
    c.ball(torso, (0, 0.36, -0.01), (0.2, 0.2, 0.225), down, (-14, 0, 0))
    c.ball(torso, (0, 0.4, 0.08), (0.17, 0.17, 0.16), down)
    c.ball("head", (0, 0.74, 0.11), (0.146, 0.138, 0.146), down, k=0.09)
    for s, t in LR:
        w = m.bone(f"wing{t}", (s * 0.17, 0.46, 0.04), trunk)
        p = m.clay(k=0.02, detail=48, tris=700, joint=0.01)
        p.ball(w, (s * 0.196, 0.385, -0.02), (0.03, 0.085, 0.12), down, (-16, s * -8, s * 6))
        g = m.bone(f"leg{t}", (s * 0.082, 0.24, 0.0), trunk)
        c.limb(g, (s * 0.08, 0.24, 0.0), (s * 0.082, 0.16, -0.01), 0.055, 0.03, down, k=0.03)
        m.solid(g, feet, rod([(s * 0.082, 0.17, -0.01), (s * 0.084, 0.09, -0.022), (s * 0.085, 0.02, 0.01)], [0.017, 0.015, 0.014], 9, 6))
        tips = []
        for deg, share in ((-30, 1.0), (0, 1.12), (30, 1.0), (180, 0.55)):
            a = math.radians(deg)
            d = vec((math.sin(a), 0, math.cos(a)))
            base = vec((s * 0.085, 0.016, 0.012))
            tips.append(base + d * 0.105 * share)
            m.solid(g, feet, rod([base, base + d * 0.055 * share + UP * 0.004, tips[-1] - UP * 0.008], [0.0125, 0.011, 0.006], 7, 6))
        if webbed:
            for p0, q0 in ((tips[0], tips[1]), (tips[1], tips[2])):
                v = np.stack([vec((s * 0.085, 0.014, 0.0)), p0, (p0 + q0) / 2 * 0.95, q0])
                m.solid(g, feet, Solid(v.astype(F), np.tile(UP, (4, 1)).astype(F), np.array([(0, 1, 2), (0, 2, 3)])))
    m.comb(torso, (0, -0.35, -1))
    m.comb("head", lambda p: p - vec((0, 0.76, 0.5)))
    beak(b, long * 2.6 if flat else 0.056, 0.024, 0.026 if not flat else 0.046, bill, y=-0.022, flat=flat, hook=0.1 if flat else 0.25, open_=24)
    return b


@toy
def chick() -> Model:
    b = fluffy("chick", wool("#f2b848", 0.045), bill=horn("#c88a5c", 0.4), feet=Mat("#cf9458", rough=0.5, fuzz=0, stuff="scales"))
    eyes(b, 0.026, 0.018, 0.0225, side=54, iris="#1c120c", pupil=40, lid=Mat("#c8a050", rough=0.8, stuff="skin"), look=("open", "wide"))
    b.m.pose("b", head=(-14, 0, 0), wingL=(-10, 0, 74), wingR=(-10, 0, -74))
    return b.m


def _duck(name: str, white: Mat, wing: Mat, bill: Mat) -> Build:
    b = bird(name, white, body=(0.17, 0.155, 0.245), body_at=(0, 0.3, -0.02), lean=10, neck=(0.088, 0.058), head_at=(0, 0.72, 0.15), skull=0.074, wing=(wing,), wing_long=0.36, legs=Mat("#cf7a2c", rough=0.5, fuzz=0, stuff="scales"), leg_r=0.0145, toe=0.1, webbed=True, cover=white, stance=0.45)
    beak(b, 0.115, 0.021, 0.034, bill, y=-0.012, flat=0.75, hook=0.15, open_=22)
    t = b.m.bone("tail1", (0, 0.34, -0.22), "body")
    u = np.linspace(-1, 1, 9)
    feathers(b.m, t, np.stack([(q * 0.05, 0.35, -0.2) for q in u]), np.stack([(q * 0.4, 0.42, -0.9) for q in u]), 0.14 - 0.025 * np.abs(u), 0.024, [wing], np.tile(vec((0, 1, 0.3)), (9, 1)), -0.12)
    return b


@toy
def duck() -> Model:
    b = _duck("duck", plume("#eeeae0", 0.022), quill("#e6e2d8"), horn("#d08a34", 0.34))
    eyes(b, 0.006, 0.014, 0.0145, side=64, iris="#1c1814", pupil=40, lid=Mat("#e6e0d4", rough=0.7, stuff="skin"), look=("open", "wide"))
    crow_out(b.m, 72)
    return b.m


@toy
def puddle_duck() -> Model:
    b = fluffy("puddle-duck", wool("#e4bc58", 0.042), bill=horn("#b8783c", 0.36), feet=Mat("#b87838", rough=0.5, fuzz=0, stuff="scales"), webbed=True, flat=0.7, long=0.04)
    m = b.m
    # A sou'wester, dripping wet.
    red = Mat("#b8281e", rough=0.16, fuzz=0, stuff="plain")
    hat = m.clay(k=0.03, detail=76, tris=2000, joint=0.01)
    hat.ball("head", (0, 0.795, 0.095), (0.152, 0.12, 0.152), red)
    hat.disc("head", (0, 0.802, 0.08), 0.21, 0.008, 0.007, red, rot=(12, 0, 0), k=0.03)
    hat.cut(lambda p: p[:, 1] - 0.79 + (p[:, 2] - 0.08) * 0.2, 0.004)
    hat.cut(lambda p: d_ball(p, (0, 0.76, 0.095), (0.146, 0.125, 0.146)), 0.004)
    b.c.trim((0, 0.86, 0.1), 0.16, 0.1, 0.03)
    m.solid("root", Mat("#4c5c60", rough=0.04, fuzz=0), cylinder(0.36, 0.008, 0.008, 40).moved((0, 0.008, 0.02), None, (1, 1, 0.8)))
    splash = m.bone("splash", (0, 0.02, 0))
    drops(m, splash, [(math.sin(a) * 0.4, 0.13 + 0.09 * (i % 3), math.cos(a) * 0.3) for i, a in enumerate(np.linspace(0, 6.28, 22, endpoint=False))], 0.018)
    m.only("b", splash)
    eyes(b, 0.026, 0.01, 0.0205, side=54, iris="#1c120c", pupil=40, lid=Mat("#c8a050", rough=0.8, stuff="skin"), look=("open", "wide"))
    m.pose("b", legL=(-34, 0, 0), body=dict(t=(0, 0.05, 0)), head=(-14, 0, 0), wingL=(-10, 0, 74), wingR=(-10, 0, -74))
    return m


# --- the sun -------------------------------------------------------------------------------------

FIRE, CREASE = Mat("#ffb648", rough=0.8, glow=0.62, fuzz=0, stuff="ember"), Mat("#a8481a", rough=0.8, glow=0.25, fuzz=0, stuff="ember")


def _sunny(name: str, cap: bool = False) -> Build:
    """A star seen close up: a boiling surface, and tongues of fire all round it."""
    m = Model(name, yaw=0)
    body = m.bone("body", (0, 0.5, 0))
    m.bone("head", (0, 0.5, 0), body)
    c = m.clay(k=0.05, detail=126, tris=6400)
    b = Build(m, c, vec((0, 0.5, 0)), np.eye(3, dtype=F))
    c.ball("head", (0, 0.5, 0), 0.3, FIRE)
    c.ball("head", (0, 0.47, 0.27), (0.034, 0.045, 0.045), FIRE, k=0.05)
    for s in (-1, 1):
        c.ball("head", (s * 0.15, 0.43, 0.2), (0.09, 0.07, 0.06), FIRE, k=0.08)
        c.ball("head", (s * 0.11, 0.575, 0.235), (0.075, 0.024, 0.04), FIRE, k=0.05)
    ray = m.bone("spinrays", (0, 0.5, -0.03), body)
    g = np.random.default_rng(4)
    fringe = m.clay(k=0.02, detail=120, tris=4600, joint=0.02)
    for i in range(34):
        a = (i + g.uniform(-0.3, 0.3)) * 2 * math.pi / 34
        far = g.uniform(0.36, 0.5)
        curl = g.uniform(-0.22, 0.22)
        path = [(math.sin(a + curl * t) * (0.25 + (far - 0.25) * t), 0.5 + math.cos(a + curl * t) * (0.25 + (far - 0.25) * t), -0.05 + g.uniform(-0.02, 0.02)) for t in (0, 0.5, 1)]
        fringe.tube(ray, path, [0.045, 0.024, 0.004], Mat(("#ff9a30", "#ffb648", "#ff8420")[i % 3], rough=0.8, glow=0.66, fuzz=0, stuff="ember"), 5, k=0.014)
    m.traits["spinrays"] = "z"
    if cap:
        blue, white = knitted("#3c5c8c"), knitted("#e6dcc8")
        hat = m.clay(k=0.02, detail=110, tris=3600, joint=0.03)
        t1 = m.bone("tail1", (0.08, 0.84, 0.0), "head")
        t2 = m.bone("tail2", (0.24, 0.86, 0.02), t1)
        hat.tube(["head", t1, t2], [(-0.06, 0.74, 0.02), (0.02, 0.88, 0.01), (0.18, 0.93, 0.03), (0.33, 0.8, 0.06), (0.37, 0.68, 0.08)], [0.2, 0.135, 0.085, 0.05, 0.03], [blue, white] * 5, 24)
        hat.ring("head", (-0.075, 0.72, 0.02), 0.18, 0.034, white, rot=(6, 0, 16), k=0.01)
        hat.weather(0.008, 11, 3, 2)
        hat.ball(t2, (0.375, 0.64, 0.085), 0.05, wool("#e6dcc8", 0.03), k=0.01)
        m.traits["wags"] = 0.35
    m.traits["floats"] = 1
    return b


@toy
def sun_sleepy() -> Model:
    b = _sunny("sun-sleepy", cap=True)
    visage(b, 0.108, 0.02, 0.046, FIRE, CREASE, look=("shut", "shut"), mouth_y=-0.115, mouth=0.06)
    b.m.pose("b", head=(0, 0, -7), body=dict(s=(1.03, 1.05, 1.03)))
    return b.m


@toy
def sun_peek() -> Model:
    b = _sunny("sun-peek", cap=True)
    visage(b, 0.108, 0.02, 0.046, FIRE, CREASE, look=("half", "shut"), mouth_y=-0.115, mouth=0.07)
    m = b.m
    m.pose("a", lidL=m.poses["b"]["lidL"]["r"])
    m.pose("b", head=(-10, 0, 8), body=dict(s=(1.05, 1.08, 1.05)))
    return m


@toy
def sun_awake() -> Model:
    b = _sunny("sun-awake")
    visage(b, 0.108, 0.025, 0.046, FIRE, CREASE, look=("open", "soft"), mouth_y=-0.11, mouth=0.09)
    b.m.pose("b", body=dict(s=(1.05, 1.05, 1.05)))
    return b.m
