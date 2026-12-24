"""Sleepy animals. Their second pose is fast asleep."""
from kinds import *  # noqa: F403
from workshop import toy

INNER = hide("#c89484", 0.6)
CREAM = coat("#e8dcc6", 0.034)


def foxy(b: Build, red: Mat, dark: Mat, white: Mat, look: tuple[str, str], open_: float = 24, shut: float = 0, neck: tuple = ((0, 0.46, 0.04), 0.082, 0.07), at: Vec = (0, 0.665, 0.125), down: float = 6) -> None:
    """The head of a fox: a broad brow, a fine sharp muzzle, and white cheeks."""
    m, c = b.m, b.c
    head(b, at, down, (0.092, 0.08, 0.086), (0.182, 0.04, 0.04, 0.021), red, snout=red, wide=1.2, cheek=0.04, neck=neck, k=0.035)
    jaw(b, (0, -0.052, 0.03), (0, -0.062, 0.142), (0.026, 0.0155), white, open_=open_, shut=shut, teeth=0.018)
    lips(b, -0.052, 0.036, 0.055, smile=0.42)
    nosepad(b, (0, -0.026, 0), (0.0165, 0.0125, 0.013))
    to = np.linalg.inv(b.tilt)
    c.patch(lambda p: np.maximum(((p - b.skull) @ to.T)[:, 1] + 0.024 + 0.2 * np.clip(((p - b.skull) @ to.T)[:, 2], 0, 1) - 0.32 * np.abs(p[:, 0]) + 0.006 * noise(p, 30, 2), 0.0 - ((p - b.skull) @ to.T)[:, 2]), white, on="head")
    ear(b, (0.056, 0.05, -0.012), 0.125, 0.048, red, hide("#e0d0bc", 0.7, 0.03), shape="pointed", tilt=15, turn_=16, lean=-4, cup=0.9, tip=dark, hair=0.6)
    whiskers(b, (0.024, -0.04, 0.1), 0.085, Mat("#2c2420", rough=0.4, fuzz=0), count=4)
    eyes(b, 0.041, 0.012, 0.0195, side=20, iris="#a8681c", pupil=24, ring=64, lid=red, look=look)


@toy
def fox() -> Model:
    red, dark = coat("#b8561e", 0.04), coat("#2a1c18", 0.02)
    b = sitter("fox", red, under=CREAM, high=0.47, plump=0.88, front=(0.042, 0.027), paw_mat=dark, size=0.036)
    m = b.m
    for s, t in LR:
        m.clays[1 if s > 0 else 2].patch(lambda p: p[:, 1] - 0.19 - 0.02 * noise(p, 16, 2), dark)
    foxy(b, red, dark, CREAM, ("open", "shut"), 0)
    tail(b, [(0, 0.08, -0.2), (0.17, 0.09, -0.28), (0.32, 0.1, -0.14), (0.31, 0.11, 0.06)], [0.032, 0.056, 0.062, 0.02], [coat("#b8561e", 0.07)] * 3 + [coat("#e8dcc6", 0.07)])
    curl(m, drop=0.42)
    return m


def bunny(name: str, fur_: Mat, belly: Mat, look: tuple[str, str], *, iris: str = "#4c3018", high: float = 0.4) -> Build:
    b = sitter(name, fur_, under=belly, high=high, plump=0.98, front=(0.036, 0.025), size=0.032, haunch=1.18, chest=0.9)
    bunny_head(b, fur_, belly, look, (0, high + 0.165, 0.115), ((0, high - 0.02, 0.04), 0.076, 0.062), iris=iris)
    m = b.m
    t = m.bone("tail1", (0, 0.13, -0.24), "body")
    m.clays[0].ball(t, (0, 0.15, -0.262), (0.044, 0.046, 0.04), wool(belly.hex, 0.045), k=0.02)
    return b


def bunny_head(b: Build, fur_: Mat, belly: Mat, look: tuple[str, str], at: Vec, neck: tuple, *, iris: str = "#4c3018", ear_long: float = 0.27, down: float = 10, big: float = 1.0, tip: Mat | None = None) -> None:
    head(b, at, down, (0.069 * big, 0.074 * big, 0.092 * big), (0.128 * big, 0.022, 0.046, 0.029), fur_, wide=1.3, cheek=0.034, neck=neck, k=0.04)
    jaw(b, (0, -0.05, 0.03), (0, -0.056, 0.094 * big), (0.024, 0.0135), belly, open_=11, tongue=0)
    lips(b, -0.043, 0.024, 0.07, smile=0.1, split=0.026)
    nosepad(b, (0, -0.012, 0), (0.0115, 0.0075, 0.008), PINK_NOSE)
    ear(b, (0.026 * big, 0.058 * big, -0.03), ear_long, 0.04, fur_, INNER, shape="long", tilt=9, turn_=30, lean=-12, cup=0.95, hair=0.4, tip=tip)
    whiskers(b, (0.024, -0.03, 0.09), 0.085, count=4)
    eyes(b, 0.05 * big, 0.016, 0.0225 * big, side=54, iris=iris, pupil=34, ring=74, lid=fur_, look=look)


@toy
def rabbit() -> Model:
    b = bunny("rabbit", coat("#9c8c7c", 0.036), coat("#e4dccc", 0.036), ("open", "shut"))
    curl(b.m, drop=0.31, ahead=0.13, flat=0.68)
    b.m.pose("b", earL=(-64, 0, -10), earR=(-64, 0, 10))
    return b.m


@toy
def bear() -> Model:
    brown, light = coat("#5c3a22", 0.055), coat("#a07c54", 0.04)
    b = sitter("bear", brown, high=0.52, plump=1.24, front=(0.07, 0.052), size=0.058, chest=1.3, wide=1.25, haunch=1.12)
    head(b, (0, 0.735, 0.12), 8, (0.122, 0.108, 0.112), (0.192, 0.042, 0.062, 0.042), brown, snout=light, wide=1.2, cheek=0.058, brow=0.03, neck=((0, 0.5, 0.04), 0.12, 0.1))
    jaw(b, (0, -0.07, 0.03), (0, -0.082, 0.148), (0.038, 0.028), light, open_=0, wide=1.1)
    lips(b, -0.07, 0.052, 0.07, smile=0.3, split=0.02)
    nosepad(b, (0, -0.02, 0), (0.0285, 0.0205, 0.02))
    ear(b, (0.082, 0.072, -0.02), 0.066, 0.042, brown, coat("#7c5a3c", 0.02), shape="round", tilt=24, turn_=14, lean=0, cup=1.4, hair=0.7, thick=0.017)
    eyes(b, 0.046, 0.018, 0.0165, side=16, iris="#2c180c", pupil=34, lid=brown, look=("open", "shut"))
    curl(b.m, drop=0.42, ahead=0.16, flat=0.62)
    return b.m


@toy
def raccoon() -> Model:
    grey, dark, pale = coat("#807a72", 0.05), coat("#28221f", 0.03), coat("#ded6c8", 0.034)
    b = sitter("raccoon", grey, under=pale, high=0.46, plump=1.08, front=(0.044, 0.029), paw_mat=dark, size=0.037)
    m, c = b.m, b.c
    head(b, (0, 0.655, 0.12), 8, (0.106, 0.084, 0.086), (0.156, 0.042, 0.042, 0.021), grey, snout=pale, wide=1.2, cheek=0.05, neck=((0, 0.45, 0.04), 0.09, 0.076))
    jaw(b, (0, -0.054, 0.03), (0, -0.062, 0.118), (0.026, 0.0155), pale, open_=0)
    lips(b, -0.052, 0.034, 0.055, smile=0.4)
    nosepad(b, (0, -0.026, 0), (0.0165, 0.0125, 0.012))
    for s in (-1, 1):  # The mask, and the white brows over it.
        c.patch(lambda p, s=s: d_ball(p, tuple(b.on_head(s * 0.055, 0.052, 0.05)), (0.062, 0.018, 0.08), (0, 0, s * -10)) + 0.004 * noise(p, 40, 2), pale, on="head")
        c.patch(lambda p, s=s: d_ball(p, tuple(b.on_head(s * 0.062, 0.006, 0.055)), (0.058, 0.03, 0.08), (0, 0, s * -20)) + 0.004 * noise(p, 40, 4), dark, on="head")
    c.patch(lambda p: np.maximum(np.abs(p[:, 0]) - 0.012, b.on_head(0, 0, 0.05)[2] - p[:, 2]), dark, on="head")
    ear(b, (0.07, 0.056, -0.02), 0.07, 0.038, grey, coat("#dcd4c6", 0.02), shape="round", tilt=20, turn_=18, lean=0, cup=1.2, hair=0.6)
    tail(b, [(0, 0.08, -0.2), (0.18, 0.08, -0.27), (0.31, 0.1, -0.13), (0.31, 0.12, 0.04)], [0.036, 0.05, 0.052, 0.024], [coat("#807a72", 0.06), coat("#28221f", 0.06)] * 5, steps=24)
    eyes(b, 0.044, 0.008, 0.0175, side=20, iris="#24160e", pupil=36, lid=dark, look=("open", "shut"))
    curl(m, side=-8, drop=0.4)
    return m


def squirrelly(b: Build, red: Mat, white: Mat, look: tuple[str, str], at: Vec, neck: tuple, down: float = 6) -> None:
    head(b, at, down, (0.072, 0.07, 0.082), (0.122, 0.026, 0.038, 0.022), red, snout=red, wide=1.12, cheek=0.034, neck=neck, k=0.036)
    jaw(b, (0, -0.044, 0.026), (0, -0.05, 0.09), (0.021, 0.013), white, open_=12, tongue=0)
    lips(b, -0.04, 0.026, 0.055, smile=0.3, split=0.018)
    nosepad(b, (0, -0.013, 0), (0.0108, 0.0078, 0.008), PINK_NOSE)
    # Red squirrels grow tufts on their ears for the winter.
    ear(b, (0.04, 0.048, -0.02), 0.08, 0.026, red, INNER, shape="pointed", tilt=12, turn_=24, lean=-6, cup=0.8, hair=0.8)
    tuft = coat("#8c3414", 0.085)
    for s, t in LR:
        e = b.on_head(s * 0.054, 0.128, -0.03)
        b.m.clays[-1 if s < 0 else -2].ball(f"ear{t}", tuple(e), (0.008, 0.018, 0.006), tuft)
    whiskers(b, (0.02, -0.028, 0.08), 0.08, Mat("#2c2420", rough=0.4, fuzz=0), count=4)
    eyes(b, 0.047, 0.012, 0.0215, side=48, iris="#1c100a", white="#1c100a", pupil=36, ring=80, lid=white, rim=DARK_SKIN, look=look)


def acorn_(m: Model, bone: str, at: Vec, r: float) -> None:
    x, y, z = at
    m.solid(bone, Mat("#94602c", rough=0.26, fuzz=0, stuff="wood"), sphere((r, r * 1.3, r), 18).moved((x, y, z)))
    m.solid(bone, Mat("#7c6444", rough=0.9, fuzz=0.2, stuff="scales"), sphere((r * 1.14, r * 0.68, r * 1.14), 18).moved((x, y + r * 0.8, z)))
    m.solid(bone, Mat("#5c4a36", rough=0.9, fuzz=0, stuff="bark"), rod([(x, y + r * 1.3, z), (x + r * 0.2, y + r * 1.9, z)], r * 0.13, 7, 2))


@toy
def squirrel() -> Model:
    red, white = coat("#a44a1e", 0.034), coat("#eee2ce", 0.034)
    b = sitter("squirrel", red, under=white, high=0.44, plump=0.86, front=(0.034, 0.022), size=0.028, haunch=1.1)
    m = b.m
    squirrelly(b, red, white, ("open", "shut"), (0, 0.605, 0.115), ((0, 0.42, 0.04), 0.076, 0.058))
    brush = coat("#94401a", 0.12)
    tail(b, [(0, 0.06, -0.2), (0.02, 0.12, -0.33), (0.04, 0.42, -0.38), (0.05, 0.7, -0.35), (0.05, 0.82, -0.44), (0.05, 0.76, -0.52)], [0.03, 0.05, 0.062, 0.06, 0.044, 0.016], [brush, brush, coat("#b05a28", 0.12), brush], steps=22)
    nut = m.bone("nut", (0, 0.36, 0.22), "body")
    acorn_(m, nut, (0, 0.35, 0.232), 0.034)
    for s, t in LR:
        m.pose("a", **{f"arm{t}": dict(r=(-66, s * -14, 0), t=(0, 0.02, 0.0))})
    m.only("a", nut)
    curl(m, drop=0.35, ahead=0.14)
    m.pose("b", tail1=(4, 20, -16), tail2=(24, 0, 0))
    return m


def mousey(b: Build, fur_: Mat, look: tuple[str, str], at: Vec, neck: tuple, down: float = 8, big: float = 1.0) -> None:
    head(b, at, down, (0.069 * big, 0.066 * big, 0.082 * big), (0.142 * big, 0.022, 0.044, 0.0155), fur_, wide=1.1, cheek=0.032, neck=neck, k=0.036)
    jaw(b, (0, -0.042, 0.026), (0, -0.041, 0.102 * big), (0.021, 0.0105), fur_, open_=15, tongue=0)
    lips(b, -0.036, 0.022, 0.06, smile=0.3, split=0.014)
    nosepad(b, (0, -0.014, 0), (0.0105, 0.0088, 0.009), PINK_NOSE)
    ear(b, (0.05 * big, 0.044 * big, -0.03), 0.112 * big, 0.055 * big, hide("#b88c7c", 0.6, 0.006), hide("#cc9c8c", 0.55), shape="round", tilt=30, turn_=18, lean=-4, cup=0.7, hair=1, thick=0.007)
    whiskers(b, (0.018, -0.024, 0.1), 0.11, count=6)
    eyes(b, 0.039 * big, 0.013, 0.0198 * big, side=42, iris="#140c08", white="#140c08", pupil=40, ring=80, lid=fur_, look=look)


@toy
def mouse() -> Model:
    brown = coat("#7c5c42", 0.026)
    b = sitter("mouse", brown, under=coat("#d8ccb8", 0.026), high=0.38, plump=0.96, front=(0.03, 0.017), paw_mat=hide("#cc9c8c", 0.55), size=0.026, haunch=1.0, chest=0.86, claws=None)
    mousey(b, brown, ("open", "shut"), (0, 0.53, 0.12), ((0, 0.37, 0.04), 0.072, 0.056))
    tail(b, [(0, 0.05, -0.22), (0.18, 0.02, -0.3), (0.34, 0.022, -0.16), (0.36, 0.03, 0.08), (0.26, 0.03, 0.2)], [0.017, 0.0135, 0.0105, 0.008, 0.003], hide("#c09080", 0.55), steps=24)
    curl(b.m, drop=0.29, ahead=0.12, flat=0.66)
    return b.m


def prickly(name: str, standing: bool, look: tuple[str, str]) -> Build:
    face, belly = coat("#94765a", 0.02), coat("#c4aa88", 0.032)
    if standing:
        b = upright(name, belly, plump=1.24, head_y=0.68, hand=hide("#8c6c5c", 0.6), foot=hide("#8c6c5c", 0.6), arm_r=(0.032, 0.022), shoulders=0.1, foot_long=1.3)
        at, neck, y0 = (0, 0.69, 0.05), ((0, 0.58, 0.01), 0.08, 0.06), 0.45
    else:
        b = sitter(name, belly, high=0.38, plump=1.06, front=(0.034, 0.022), paw_mat=hide("#8c6c5c", 0.6), size=0.03, haunch=0.92)
        at, neck, y0 = (0, 0.52, 0.12), ((0, 0.37, 0.04), 0.08, 0.06), 0.24
    m = b.m
    head(b, at, 10, (0.069, 0.064, 0.072), (0.142, 0.026, 0.04, 0.0165), face, wide=1.05, cheek=0.03, neck=neck, k=0.034)
    jaw(b, (0, -0.04, 0.024), (0, -0.043, 0.1), (0.02, 0.0105), belly, open_=0 if look[1] == "shut" else 18, tongue=0.5)
    lips(b, -0.036, 0.022, 0.06, smile=0.5)
    nosepad(b, (0, -0.016, 0), (0.014, 0.012, 0.012))
    ear(b, (0.05, 0.03, -0.012), 0.042, 0.027, face, INNER, shape="round", tilt=40, turn_=12, lean=0, cup=1.0, hair=0.6)
    eyes(b, 0.036, 0.011, 0.0162, side=34, iris="#140c08", white="#140c08", pupil=40, ring=80, lid=face, look=look)
    # A cloak of prickles over the back and the brow.
    brown = Mat("#8c7050", rough=0.45, fuzz=0)
    skull = m.clay(k=0.03, detail=60, tris=900, joint=0.01)
    skull.ball("head", tuple(b.on_head(0, 0.022, -0.03)), (0.078, 0.066, 0.068), Mat("#4c382a", rough=0.9, fuzz=0, stuff="fur"))
    top = b.on_head(0, 0, 0)
    spines(m, "head", skull, 220, 0.075, 0.0028, [brown], lambda p: p[1] > top[1] + 0.026 - 0.4 * (p[2] - top[2] - 0.0) * -1 * 0 and p[2] < top[2] + 0.05, 3)
    back = m.clay(k=0.05, detail=70, tris=1500, joint=0.01)
    if standing:
        back.limb("torso", (0, 0.36, -0.045), (0, 0.6, -0.03), 0.125, 0.09, Mat("#4c382a", rough=0.9, fuzz=0, stuff="fur"))
        back.cut(lambda p: 0.012 - p[:, 2], 0.02)
        spines(m, "torso", back, 420, 0.1, 0.0031, [brown], lambda p: p[2] < 0.0, 5)
    else:
        back.ball("torso", (0, 0.2, -0.12), (0.172, 0.17, 0.18), Mat("#4c382a", rough=0.9, fuzz=0, stuff="fur"))
        back.limb("torso", (0, 0.24, -0.1), (0, 0.4, 0.0), 0.15, 0.09, Mat("#4c382a", rough=0.9, fuzz=0, stuff="fur"))
        back.cut(lambda p: p[:, 2] * -1 + 0.03 - 0.5 * (p[:, 1] - 0.3), 0.02)
        spines(m, "torso", back, 520, 0.1, 0.0031, [brown], lambda p: p[2] < 0.05 and p[1] > 0.04, 5)
    del y0
    return b


@toy
def hedgehog() -> Model:
    b = prickly("hedgehog", False, ("open", "shut"))
    curl(b.m, drop=0.27, ahead=0.12, flat=0.72)
    return b.m


@toy
def owl() -> Model:
    brown, pale, dark = plume("#7c5c3c", 0.034), plume("#c4a478", 0.034), quill("#5c4028")
    b = bird("owl", brown, body=(0.185, 0.24, 0.185), body_at=(0, 0.36, -0.02), lean=66, breast=pale, neck=(0.13, 0.12), head_at=(0, 0.71, 0.03), skull=0.145, wing=(dark, quill("#6c4c30"), quill("#8c6c48")), wing_long=0.44, legs=Mat("#8c7448", rough=0.6, fuzz=0, stuff="scales"), leg_r=0.017, toe=0.07, thigh=pale, cover=brown, stance=0.42, yaw=16)
    m, c = b.m, b.c
    for s in (-1, 1):  # The face is two shallow dishes that gather sound.
        c.disc("head", (s * 0.062, 0.715, 0.13), 0.082, 0.018, 0.012, coat("#cdb088", 0.024), rot=(82, 0, s * -20), k=0.014)
        c.patch(lambda p, s=s: np.abs(d_ball(p * vec((1, 1, 0)), (s * 0.062, 0.715, 0), (0.084, 0.09, 1))) - 0.0075, coat("#4c341e", 0.018), on="head")
    r = np.random.default_rng(4)
    for i in range(70):  # Streaks on the breast.
        x, y = r.uniform(-0.14, 0.14), r.uniform(0.17, 0.54)
        c.patch(lambda p, x=x, y=y: np.maximum(d_ball(p, (x, y, 0.2), (0.0065, 0.026, 0.3)), 0.02 - p[:, 2]), plume("#5c4028", 0.034), on="torso")
    ear(b, (0.082, 0.1, 0.0), 0.12, 0.034, coat("#5c4028", 0.05), None, shape="pointed", tilt=30, turn_=10, lean=-4, cup=0.6, hair=1, thick=0.014)
    beak(b, 0.036, 0.034, 0.02, horn("#4c4438", 0.4), y=-0.022, hook=1.5, open_=0)
    m.solid("beakU", horn("#4c4438", 0.36), rod([(0, 0.695, 0.17), (0, 0.67, 0.19), (0, 0.635, 0.178)], [0.014, 0.0135, 0.003], 10, 8))
    t = m.bone("tail1", (0, 0.2, -0.16), "body")
    u = np.linspace(-1, 1, 9)
    feathers(m, t, np.stack([(q * 0.05, 0.22, -0.15) for q in u]), np.stack([(q * 0.16, -1, -0.42) for q in u]), np.full(9, 0.24), 0.028, [dark, quill("#8c6c48")], np.tile(vec((0, 0.3, -1)), (9, 1)), 0.05)
    eyes(b, 0.06, 0.012, 0.042, side=8, iris="#d88a18", white="#d88a18", pupil=24, ring=72, lid=coat("#cdb088", 0.0), rim=Mat("#1c1410", rough=0.5, fuzz=0), look=("open", "shut"), out=0.44)
    m.pose("b", head=dict(t=(0, -0.04, 0.02), r=(12, 0, 6)), torso=dict(s=(1.05, 0.94, 1.04)), wingL=dict(r=(-8, 0, -4), t=(-0.02, -0.02, 0.03)), wingR=dict(r=(-8, 0, 4), t=(0.02, -0.02, 0.03)))
    return m


@toy
def deer() -> Model:
    tan, white = coat("#94602f", 0.02), coat("#e8dac0", 0.024)
    b = quad("deer", tan, high=0.6, long=0.215, chest=(0.1, 0.125, 0.115), rump=(0.11, 0.125, 0.13), waist=0.1, stance=(0.6, 0.6), front=(0.048, 0.03, 0.018, 0.0145), back=(0.07, 0.036, 0.0195, 0.015), foot="hoof", size=0.022, foot_mat=HOOF, yaw=40)
    m, c = b.m, b.c
    c.patch(lambda p: p[:, 1] - 0.375 - 0.02 * noise(p, 9, 3) + 0.4 * np.clip(np.abs(p[:, 0]) - 0.05, 0, 1), white, on="torso")
    head(b, (0, 0.885, 0.36), 30, (0.054, 0.056, 0.066), (0.142, 0.026, 0.038, 0.022), tan, wide=1.1, neck=((0, 0.55, 0.2), 0.082, 0.045), k=0.036)
    jaw(b, (0, -0.045, 0.02), (0, -0.05, 0.1), (0.024, 0.0145), white, open_=0)
    lips(b, -0.04, 0.026, 0.06, smile=0.25)
    nosepad(b, (0, -0.02, 0), (0.0165, 0.0125, 0.011))
    c.patch(lambda p: d_ball(p, tuple(b.on_head(0, -0.055, 0.1)), (0.05, 0.026, 0.06)), white, on="head")
    ear(b, (0.045, 0.034, -0.03), 0.145, 0.045, tan, hide("#d8b8a0", 0.6, 0.016), shape="leaf", tilt=54, turn_=20, lean=-6, cup=0.8, hair=0.8)
    r = np.random.default_rng(5)
    for s in (-1, 1):
        for i in range(17):
            z, y = -0.3 + i * 0.03 + r.normal(0, 0.012), 0.55 - 0.024 * (i % 4) + r.normal(0, 0.008)
            c.spot((s * 0.1, y, z), (0.04, 0.0105, 0.0135), white, on=("torso", "legBL", "legBR"))
        for y0 in (0.045,):
            m.solid("head", horn("#6c4c34", 0.6), rod([b.on_head(s * 0.022, y0, -0.012), b.on_head(s * 0.027, y0 + 0.035, -0.02)], [0.009, 0.0065], 9, 3))
    t = m.bone("tail1", (0, 0.55, -0.33), "body")
    c.ball(t, (0, 0.52, -0.345), (0.022, 0.056, 0.02), white, (-12, 0, 0), k=0.014)
    eyes(b, 0.042, 0.01, 0.0205, side=58, iris="#1c100a", white="#1c100a", pupil=38, ring=78, lid=tan, look=("open", "shut"))
    m.pose("b", body=dict(t=(0, -0.36, 0)), head=dict(t=(0, -0.1, 0.02), r=(20, 0, 14)), earL=(0, 0, -20), earR=(0, 0, 20))
    for s, t in LR:
        m.pose("b", **{f"legF{t}": dict(r=(-86, s * 8, 0), t=(0, -0.0, 0.02)), f"legB{t}": dict(r=(-82, s * 26, 0), t=(s * 0.03, -0.0, 0))})
    return m


@toy
def frog_sleepy() -> Model:
    from growth import bloom, petal
    from jungle import froggy

    b = froggy("frog-sleepy", wet("#3c5c2c", 0.16), wet("#b8b888", 0.2), wet("#1c3018", 0.16), ("soft", "shut"))
    m = b.m
    a = np.linspace(0.5, 2 * np.pi + 0.14, 60)
    rows = [np.stack([np.sin(a) * 0.46 * k, 0.01 + 0.03 * k**7 + 0.004 * np.sin(a * 6) * k, 0.03 + np.cos(a) * 0.46 * k], axis=1) for k in np.linspace(0, 1, 9)]
    v = np.concatenate(rows).astype(F)
    f = [q for i in range(8) for j in range(59) for q in ((i * 60 + j, (i + 1) * 60 + j, i * 60 + j + 1), (i * 60 + j + 1, (i + 1) * 60 + j, (i + 1) * 60 + j + 1))]
    vein = 0.84 + 0.32 * np.clip(np.cos(np.tile(a, 9) * 16), 0, 1) ** 8
    m.solid("root", Mat("#486c34", rough=0.26, fuzz=0, stuff="leaf"), Solid(v, np.tile(UP, (len(v), 1)).astype(F), np.asarray(f), np.tile(vein[:, None], (1, 3)).astype(F)))
    lily = m.bone("lily", (-0.36, 0.03, 0.2))
    bloom(m, (-0.36, 0.035, 0.2), (0, 1, 0.15), 10, 0.15, 0.95, 0.2, petal("#eec4d0"), 2, rows=3, bone=lily)
    m.solid(lily, Mat("#dca82c", rough=0.9, fuzz=0, stuff="moss"), sphere((0.03, 0.026, 0.03), 12).moved((-0.36, 0.065, 0.2)))
    m.pose("a", body=dict(t=(0, 0.015, 0)))
    m.pose("b", torso=dict(s=(1.08, 0.86, 1.08)), head=dict(t=(0, -0.05, 0.02), r=(8, 0, 5)))
    return m


@toy
def snail() -> Model:
    m = Model("snail", yaw=56)
    body = m.bone("body", (0, 0.1, 0))
    torso = m.bone("torso", (0, 0.1, 0), body)
    head_ = m.bone("head", (0, 0.13, 0.26), body)
    skin = Mat("#8c7a62", rough=0.2, fuzz=0, stuff="scales")
    c = m.clay(k=0.05, detail=150, tris=8000, joint=0.03)
    c.tube([torso, torso, head_], [(0, 0.02, -0.52), (0, 0.055, -0.25), (0, 0.075, 0.1), (0, 0.13, 0.32), (0, 0.24, 0.42)], [0.008, 0.075, 0.1, 0.088, 0.062], skin, 16)
    c.ball(torso, (0, 0.02, -0.05), (0.13, 0.034, 0.42), skin)
    c.ball(head_, (0, 0.255, 0.445), (0.062, 0.056, 0.066), skin)
    c.weather(0.0045, 26, 2, 2)
    c.cut(lambda p: p[:, 1], 0.006)
    b = Build(m, c, vec((0, 0.255, 0.445)), np.eye(3, dtype=F))
    for s, t in LR:
        stalk = m.bone(f"ear{t}", (s * 0.026, 0.295, 0.45), head_)
        path = curve([(s * 0.026, 0.285, 0.45), (s * 0.044, 0.4, 0.475), (s * 0.07, 0.5, 0.49)], 9)
        m.solid(stalk, skin, rod([tuple(p) for p in path], np.linspace(0.0175, 0.0115, 10), 10, 9, smooth=False))
        m.solid(stalk, Mat("#1c1612", rough=0.08, fuzz=0), sphere(0.0195, 18).moved((s * 0.071, 0.508, 0.491)))
        m.solid(stalk, GLINT, sphere((0.004, 0.004, 0.002), 6).moved((s * 0.071 - 0.005, 0.518, 0.508)))
        m.solid(head_, skin, rod([(s * 0.03, 0.225, 0.49), (s * 0.042, 0.2, 0.545)], [0.0125, 0.008], 9, 4))
    # The shell is a log spiral, striped along its growth.
    home = m.bone("shell", (0, 0.3, -0.08), body)
    turns_, seg, along = 3.1, 26, 150
    t = np.linspace(0, 1, along + 1)
    a = t * turns_ * 2 * np.pi - 0.6
    r = 0.012 * np.exp(t * 3.05)
    side = 0.11 * (1 - t) ** 1.3
    mid = np.stack([side * 0.95 + 0.0, 0.31 - np.sin(a) * r * -1, -0.1 + np.cos(a) * r], axis=1)
    tube = r * 0.62 + 0.004
    w = np.linspace(0, 2 * np.pi, seg + 1)
    out = np.stack([np.zeros(along + 1), np.sin(a), np.cos(a)], axis=1)
    v, n, tone = [], [], []
    for j in w:
        d = out * math.cos(j) + vec((1, 0, 0)) * math.sin(j)
        v.append(mid + d * tube[:, None] * vec((1.05, 1, 1)))
        n.append(d)
        stripe = 0.5 + 0.5 * math.cos(j * 3 + 0.4)
        ribs = 0.93 + 0.12 * np.sin(t**1.5 * 260)
        tone.append((vec((0.62, 0.4, 0.2)) * (1 - stripe) + vec((0.9, 0.76, 0.52)) * stripe)[None] * ribs[:, None] * (0.75 + 0.4 * t[:, None]))
    v, n, tone = (np.concatenate(q).astype(F) for q in (v, n, tone))
    k = along + 1
    f = np.array([q for i in range(seg) for j in range(along) for q in ((i * k + j, (i + 1) * k + j, i * k + j + 1), (i * k + j + 1, (i + 1) * k + j, (i + 1) * k + j + 1))])
    m.solid(home, Mat("#ffffff", rough=0.24, fuzz=0), Solid(v, n, f, tone))
    lips(b, -0.024, 0.026, 0.02, smile=0.2, mat=Mat("#3c3024", rough=0.4, fuzz=0))
    m.pose("b", head=dict(t=(0, -0.07, -0.05), r=(20, 0, 0)), earL=dict(s=(1, 0.4, 1), t=(0, -0.02, 0)), earR=dict(s=(1, 0.4, 1), t=(0, -0.02, 0)))
    return m


@toy
def moon() -> Model:
    m = Model("moon", yaw=0)
    body = m.bone("body", (0, 0.5, 0))
    m.bone("head", (0, 0.5, 0), body)
    m.traits["floats"] = 1
    pale = Mat("#e4dcc6", rough=0.95, glow=0.52, fuzz=0, stuff="regolith")
    crease = Mat("#847a68", rough=0.95, glow=0.2, fuzz=0, stuff="regolith")
    c = m.clay(k=0.04, detail=130, tris=9000)
    b = Build(m, c, vec((0, 0.52, 0)), np.eye(3, dtype=F))
    c.ball("head", (0, 0.52, 0), 0.34, pale)
    c.ball("head", (0, 0.49, 0.32), (0.034, 0.045, 0.04), pale, k=0.06)
    for s in (-1, 1):
        c.ball("head", (s * 0.16, 0.44, 0.24), (0.09, 0.07, 0.06), pale, k=0.08)
        c.ball("head", (s * 0.12, 0.6, 0.275), (0.08, 0.024, 0.04), pale, k=0.05)
    g = np.random.default_rng(3)
    for i in range(38):
        d = unit(g.normal(size=3) + vec((0, 0.1, 0.35)))
        if abs(d[0]) < 0.7 and -0.8 < d[1] < 0.5 and d[2] > 0:
            continue
        q = 0.012 + 0.06 * g.random() ** 2.5
        c.cut(lambda p, d=d, q=q: d_ball(p, tuple(vec((0, 0.52, 0)) + d * (0.34 + q * 0.55)), q), q * 0.4)
    c.patch(lambda p: 0.1 - 0.4 * noise(p, 3.4, 6), Mat("#b8ae98", rough=0.95, glow=0.4, fuzz=0, stuff="regolith"))
    puff_ = m.clay(k=0.03, detail=120, tris=5200, joint=0.01)
    from nature import vapour, VAPOUR

    vapour(puff_, ((-0.32, 0.2, 0.08, 0.12), (-0.17, 0.15, 0.19, 0.12), (0.02, 0.12, 0.22, 0.11), (0.19, 0.14, 0.19, 0.12), (0.34, 0.2, 0.08, 0.125), (-0.47, 0.17, 0.02, 0.075), (0.48, 0.17, 0.02, 0.075)), VAPOUR, body, 5, 0.6)
    cap = m.bone("cap", (0, 0.78, 0), "head")
    violet, trim = knitted("#4c3f6c"), knitted("#d8ccb4")
    hat = m.clay(k=0.02, detail=110, tris=3400, joint=0.03)
    t2 = m.bone("tail2", (0.2, 0.95, 0.02), cap)
    hat.tube([cap, cap, t2], [(-0.04, 0.72, 0.0), (0.04, 0.9, 0.0), (0.2, 0.97, 0.03), (0.35, 0.84, 0.07), (0.38, 0.72, 0.09)], [0.245, 0.155, 0.09, 0.05, 0.03], violet, 22)
    hat.ring(cap, (-0.05, 0.71, 0.0), 0.225, 0.036, trim, rot=(4, 0, 14), k=0.01)
    hat.weather(0.008, 11, 3, 2)
    hat.ball(t2, (0.385, 0.68, 0.095), 0.05, wool("#d8ccb4", 0.03), k=0.01)
    m.only("b", cap)
    visage(b, 0.118, 0.02, 0.046, pale, crease, look=("open", "shut"), mouth_y=-0.125, mouth=0.07, iris="#5c6470", white="#dcd8cc")
    m.pose("b", head=(0, 0, -6))
    return m
