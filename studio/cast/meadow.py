"""Farm animals and garden birds, from Microsoft's Rocketbox. `studio/tame.py` brings them in."""
from __future__ import annotations

import math
from typing import Sequence

from anatomy import feathers
from clay import noise
from kinds import *  # noqa: F403
from pelt import Pelt, look, pelt, smooth
from workshop import toy

LR = ((1, "L"), (-1, "R"))
FOUR = [
    ("body", ""), ("torso", "Spine"), ("neck", "Neck"), ("neck.head", "Head|Eye"), ("head.jaw", "Mouth"), ("head.earL", "Ear L"), ("head.earR", "Ear R"),
    ("legFL", " L (Clavicle|UpperArm)"), ("legFL.kneeFL", " L (Forearm|Hand|Finger)"), ("legFR", " R (Clavicle|UpperArm)"), ("legFR.kneeFR", " R (Forearm|Hand|Finger)"),
    ("legBL", " L Thigh"), ("legBL.kneeBL", " L (Calf|Foot|Toe)"), ("legBR", " R Thigh"), ("legBR.kneeBR", " R (Calf|Foot|Toe)"),
]
FOUR_PIVOTS = {"legFL": " L UpperArm", "legFR": " R UpperArm", "neck": "Neck$", "torso": "Spine$", "head": "Head$"}
TWO = [
    ("body", ""), ("torso", "Spine"), ("neck", "Neck"), ("neck.head", "Head"), ("head.jaw", "Mouth"), ("foldL", " L (Clavicle|UpperArm|Forearm|Hand|Finger)"), ("foldR", " R (Clavicle|UpperArm|Forearm|Hand|Finger)"),
    ("legL", " L (Thigh|Calf|HorseLink)"), ("legL.footL", " L (Foot|Toe)"), ("legR", " R (Thigh|Calf|HorseLink)"), ("legR.footR", " R (Foot|Toe)"), ("tail1", "Tail"),
]


def _beast(name: str, found: str, yaw: float, hair: Mat, *, tail: bool = True, scale: float = 1.0) -> tuple[Model, Pelt]:
    m = Model(name, yaw=yaw)
    p = pelt(m, found, [*FOUR, *([("tail1", "Tail1?$"), ("tail1.tail2", "Tail")] if tail else [])], hair, scale=scale, pivots=FOUR_PIVOTS)
    m.traits["quad"] = 1
    face_ = p.pull("Head|Mouth|Eye")
    p.long *= 1 - 0.65 * face_
    p.long *= 1 - 0.5 * p.pull("Hand|Finger|Foot|Toe|Ear")
    return m, p


def _feet(p: Pelt, high: float, mat: Mat = HOOF) -> None:
    p.bare(p.v[:, 1] < high, mat)


def _ways(up: float = 0.08, ahead: float = 0.45) -> list[tuple[float, float, float]]:
    return [(1, up, ahead), (-1, up, ahead)]


@toy
def cow() -> Model:
    m, p = _beast("cow", "cow", 50, coat("#ffffff", 0.007))
    p.grade((1.3, 1.24, 1.2), 0.96)
    x, y, z = p.v.T
    head_ = p.pull("Head|Mouth") > 0.5
    nose = p.v[head_][p.v[head_][:, 2].argmax()]
    snout = head_ & (np.linalg.norm(p.v - nose, axis=1) < 0.06) & (p.rgb.min(axis=1) > 0.2)
    horns = head_ & (np.abs(x) > 0.07) & (y > 0.945)
    udder = (z < -0.28) & (z > -0.62) & (y < 0.47) & (np.abs(x) < 0.1) & (p.pull("Thigh|Calf") < 0.6)
    p.tint(udder * 1.0, "#d8a090", 0.55)
    p.bare(snout, Mat("#ffffff", rough=0.34, fuzz=0, stuff="leather")).bare(horns, horn("#ffffff", 0.36)).bare(udder, hide("#ffffff", 0.55))
    _feet(p, 0.035)
    brush = p.pull("Tail3|Tail4")
    p.long += 0.05 * brush
    look(m, p, iris="#2c1a10", white="#241812", pupil=40, ring=76, lid=hide("#5c3420", 0.6), rim=hide("#2c1a14", 0.5), ways=_ways(0.05, 0.5), looks=("open", "wide"))
    m.pose("a", neck=(5, 0, 0))
    m.pose("b", neck=(-16, 0, 0), head=(-14, 0, 5), jaw=(16, 0, 0), earL=(0, 0, 12), earR=(0, 0, -12), tail1=(-16, 0, 18))
    return m


def _ewe(name: str, yaw: float, young: bool = False) -> tuple[Model, Pelt]:
    m, p = _beast(name, "sheep", yaw, Mat("#ffffff", rough=0.95, fuzz=0.6, stuff="fleece", hair=0.03 if young else 0.045), scale=1.0)
    light = p.rgb @ vec((0.35, 0.4, 0.25))
    shins = p.pull("Hand|Finger|Foot|Toe") + p.pull("Forearm|Calf") * smooth(-p.v[:, 1], -0.36, -0.26)
    face_ = p.pull("Head|Mouth") * smooth(p.v[:, 2], 0.36, 0.44)
    bare_ = np.clip(shins + face_ + p.pull("Ear"), 0, 1)
    wool_ = np.array(Mat("#ece4d2" if young else "#d8ccb4").rgb) * np.clip(light / 0.44, 0.55, 1.35)[:, None]
    skin_ = np.array(Mat("#e0d4c0" if young else "#c8b8a0").rgb) * np.clip(light / 0.42, 0.25, 1.4)[:, None]
    p.rgb = (wool_ * (1 - bare_[:, None]) + skin_ * bare_[:, None]).astype(F)
    p.long *= 1 - 0.9 * bare_
    p.bare(bare_ > 0.6, coat("#ffffff", 0.006))
    p.long = np.where(bare_ > 0.6, 0.006, p.long)
    head_ = p.pull("Head|Mouth") > 0.5
    nose = p.v[head_][p.v[head_][:, 2].argmax()]
    tip = head_ & (np.linalg.norm(p.v - nose, axis=1) < 0.028)
    p.tint(tip * 1.0, "#c08c80" if young else "#8c6c60", 0.7).bare(tip, Mat("#ffffff", rough=0.36, fuzz=0, stuff="leather"))
    p.tint((p.v[:, 1] < 0.04) * 1.0, "#2c241e", 0.8)
    _feet(p, 0.04)
    return m, p


@toy
def sheep() -> Model:
    m, p = _ewe("sheep", 48)
    look(m, p, iris="#a8803c", white="#4c3c28", pupil=30, ring=70, lid=hide("#b8a890", 0.6), rim=hide("#4c382c", 0.5), ways=_ways(0.06, 0.4), looks=("open", "shut"))
    m.pose("a", neck=(4, 0, 0))
    m.pose("b", neck=(-14, 0, 0), head=(-12, 0, 4), jaw=(14, 0, 0), earL=(0, 0, 10), earR=(0, 0, -10))
    return m


@toy
def lamb() -> Model:
    """The same animal a few weeks old: a big head, long legs and not much in between."""
    m, p = _ewe("lamb", 42, young=True)
    trunk = p.pull("Pelvis|Spine|Thigh|Clavicle|UpperArm|Neck$|Tail")
    p.shape(np.ones(len(p.v)), (0, 0, 0), (1, 1, 0.8))
    p.joints[:, 2] *= 0.8
    p.eyes[:, 2] *= 0.8
    middle = vec((0, 0.62, -0.08))
    p.shape(trunk, middle, (0.74, 0.74, 0.92)).thin("Forearm|Hand|Finger|Calf|Foot|Toe", 0.9)
    at = p.at("Neck1?$").copy()
    grow = p.pull("Head|Mouth|Ear|Eye|Neck1")
    p.shape(grow, at, (1.12, 1.12, 1.0))
    p.eyes[:, :3] = at + (p.eyes[:, :3] - at) * vec((1.12, 1.12, 1.0))
    p.eyes[:, 3] *= 1.18
    look(m, p, iris="#3c2c1c", white="#2c2018", pupil=36, ring=74, lid=hide("#d0c0ac", 0.6), rim=hide("#4c382c", 0.5), ways=_ways(0.06, 0.45), looks=("open", "open"))
    m.pose("b", neck=(-14, 0, 0), head=(-10, 0, 8), jaw=(14, 0, 0), earL=(0, 0, 14), earR=(0, 0, -14), tail1=(0, 30, 0))
    return m


@toy
def deer() -> Model:
    """A roe deer, that lies down to sleep."""
    m, p = _beast("deer", "deer", 46, coat("#ffffff", 0.01), tail=False)
    p.grade((1.72, 1.4, 1.16), 0.98)
    x, y, z = p.v.T
    rump = (z < -0.86) & (y > 0.42) & (y < 0.7)
    p.tint(rump * 1.0, "#ece2d0", 0.8)
    p.long += 0.012 * rump
    head_ = p.pull("Head|Mouth") > 0.5
    nose = p.v[head_][p.v[head_][:, 2].argmax()]
    tip = head_ & (np.linalg.norm(p.v - nose, axis=1) < 0.026)
    p.tint(tip * 1.0, "#14100e").bare(tip, Mat("#ffffff", rough=0.26, fuzz=0, stuff="leather"))
    _feet(p, 0.028)
    p.face = turn((6, 0, 0)).astype(F)
    look(m, p, iris="#1c100a", white="#1c120c", pupil=46, ring=78, lid=hide("#6c4830", 0.6), rim=hide("#1c1410", 0.4), ways=_ways(0.1, 0.5), looks=("soft", "shut"))
    m.pose("a", neck=(2, 0, 0))
    fold = {}
    for s, t in LR:
        fold |= {f"legF{t}": (26, 0, s * 4), f"kneeF{t}": (-116, 0, 0), f"legB{t}": (-52, 0, s * 12), f"kneeB{t}": (-34, 0, 0)}
    m.pose("b", body=dict(t=(0, -0.4, 0)), neck=(24, 0, 0), head=(26, 0, 8), earL=(0, 0, -20), earR=(0, 0, 20), **fold)
    return m


@toy
def pig() -> Model:
    m, p = _beast("pig", "porker", 48, hide("#ffffff", 0.5, 0.007))
    p.grade((1.22, 1.12, 1.1), 0.94)
    head_ = p.pull("Head|Mouth") > 0.5
    nose = p.v[head_][p.v[head_][:, 2].argmax()]
    snout = head_ & (np.linalg.norm(p.v - nose, axis=1) < 0.07)
    p.bare(snout, Mat("#ffffff", rough=0.36, fuzz=0, stuff="leather"))
    _feet(p, 0.04)
    look(m, p, iris="#4c3424", white="#c8b8a8", pupil=30, ring=64, lid=hide("#c48c7c", 0.5), rim=hide("#7c4c40", 0.5), ways=_ways(0.12, 0.9), looks=("open", "wide"))
    m.pose("a", neck=(3, 0, 0))
    m.pose("b", neck=(-8, 0, 0), head=(-12, 0, 6), jaw=(18, 0, 0), earL=(0, 0, 14), earR=(0, 0, -14))
    return m


# --- birds ---------------------------------------------------------------------------------------


def _fowl(name: str, found: str, yaw: float, down: Mat, scale: float = 1.0) -> tuple[Model, Pelt]:
    m = Model(name, yaw=yaw)
    p = pelt(m, found, TWO, down, scale=scale, pivots={"foldL": " L UpperArm", "foldR": " R UpperArm", "neck": "Neck$"})
    p.long *= 1 - 0.6 * p.pull("Head|Mouth")
    p.long *= 1 - p.pull("Forearm|Hand|Finger") * 0.8
    return m, p


def open_wings(m: Model, p: Pelt, long: float, dark: Mat, light: Mat, under: Mat) -> None:
    """Wings for flying. They open when it calls out, and as long as it is in the air."""
    for s, t in LR:
        root = p.at(f" {t} UpperArm") + vec((s * 0.02, 0.01, 0.0))
        wing = m.bone(f"wing{t}", tuple(root), "body")
        # From the shoulder out to the wrist, and the feathers fan from there.
        n1, n2 = 9, 9
        a = np.linspace(0, 1, n1)
        arm = root + np.stack([s * long * 0.42 * a, 0.02 * a, 0.05 * np.sin(a * 3) * long], axis=1)
        way = np.stack([s * (0.05 + 0.25 * a), np.zeros(n1), -np.ones(n1)], axis=1)
        feathers(m, wing, arm, way, np.linspace(0.4, 0.5, n1) * long, 0.052 * long / 0.8, [dark, light], np.tile(vec((0, 1, 0)), (n1, 1)), 0.06)
        b = np.linspace(0, 1, n2)
        hand = arm[-1] + np.stack([s * long * 0.13 * b, 0.0 * b, 0.02 * b], axis=1)
        fan = np.radians(18 + 66 * b)
        feathers(m, wing, hand, np.stack([s * np.sin(fan), np.zeros(n2), -np.cos(fan)], axis=1), (0.5 + 0.16 * np.sin(b * 2.6)) * long, 0.04 * long / 0.8, [dark], np.tile(vec((0, 1, 0)), (n2, 1)), 0.05)
        for row, (reach_, mat) in enumerate(((0.26, light), (0.15, light))):  # Coverts, over the roots of the big ones.
            c = np.linspace(0, 1, 11)
            line = np.array([np.interp(c, np.linspace(0, 1, n1 + n2), np.concatenate([arm, hand])[:, k]) for k in range(3)]).T + vec((0, 0.012 + 0.008 * row, 0.012 * row))
            turn_ = np.radians(4 + 58 * c**2)
            feathers(m, wing, line, np.stack([s * np.sin(turn_), np.zeros(11), -np.cos(turn_)], axis=1), np.full(11, reach_ * long), 0.044 * long / 0.8, [mat], np.tile(vec((0, 1, 0)), (11, 1)), 0.05, seed=row + 3)
        c = np.linspace(0, 1, 11)
        line = np.array([np.interp(c, np.linspace(0, 1, n1 + n2), np.concatenate([arm, hand])[:, k]) for k in range(3)]).T - vec((0, 0.012, 0))
        turn_ = np.radians(4 + 58 * c**2)
        feathers(m, wing, line, np.stack([s * np.sin(turn_), np.zeros(11), -np.cos(turn_)], axis=1), np.full(11, 0.26 * long), 0.044 * long / 0.8, [under], np.tile(vec((0, -1, 0)), (11, 1)), 0.04, seed=9)
    m.only("b", "wingL").only("b", "wingR")
    m.traits["opens"] = 1


@toy
def duck() -> Model:
    """A mallard drake."""
    m, p = _fowl("duck", "mallard", 46, plume("#ffffff", 0.008))
    p.grade((1.3, 1.26, 1.24), 0.96)
    head_ = p.pull("Head|Mouth") > 0.5
    bill = head_ & (p.v[:, 2] > 0.385) & (p.rgb[:, 0] > p.rgb[:, 2] * 1.25)
    green = (p.pull("Neck[23]|Head") > 0.5) & (p.rgb[:, 1] > p.rgb[:, 0] * 1.2)
    legs = p.pull("Calf|Foot|Toe") > 0.5
    p.bare(bill, Mat("#ffffff", rough=0.32, fuzz=0)).bare(green, Mat("#ffffff", rough=0.32, metal=0.22, fuzz=0.2, stuff="feather")).bare(legs, Mat("#ffffff", rough=0.46, fuzz=0, stuff="scales"))
    p.long = np.where(green, 0.005, p.long)
    look(m, p, iris="#1c120c", white="#1c120c", pupil=46, ring=76, lid=hide("#14301f", 0.5), rim=hide("#0c1c14", 0.5), ways=_ways(0.05, 0.3), looks=("open", "wide"))
    open_wings(m, p, 0.62, quill("#6c6258"), quill("#8c8478"), quill("#dcd8d0"))
    m.pose("b", neck=(-10, 0, 0), head=(-12, 0, 0), jaw=(16, 0, 0), tail1=(-14, 0, 0))
    m.traits["walks"] = 1
    return m


def _songbird(name: str, yaw: float, back: str, breast: str, belly: str, face_: str, legs: str, scale: float = 1.0, shift: Sequence[float] = (0, 0, 0)) -> tuple[Model, Pelt]:
    """A small bird in other colours. The sparrow it was keeps its shape, and the light and dark of every feather."""
    m, p = _fowl(name, "sparrow", yaw, plume("#ffffff", 0.014), scale)
    p.v = p.v.copy()
    x, y, z = (p.v / scale).T
    seen = p.v / scale
    light = p.rgb @ vec((0.35, 0.4, 0.25))
    wings = p.pull("UpperArm|Forearm|Hand|Finger")
    # A line from the corner of the beak, down the side and under the wing: brown above, the colour of the breast below.
    above = smooth(y - np.interp(z, [-0.9, -0.3, 0.1, 0.36, 0.5], [0.06, 0.36, 0.62, 0.86, 0.9]), -0.02, 0.03)
    above = np.clip(np.maximum(above, wings + p.pull("Tail")), 0, 1)
    low_ = smooth(-(y - np.interp(z, [-0.3, 0.1, 0.4], [0.5, 0.42, 0.5])), -0.05, 0.04)
    shade = lambda q, k: np.array(Mat(q).rgb) * np.clip(0.55 + light / k * 0.45, 0.5, 1.5)[:, None]  # noqa: E731
    under = shade(breast, 0.5) * (1 - low_[:, None]) + shade(belly, 0.6) * low_[:, None]
    p.rgb = (shade(back, 0.26) * above[:, None] + under * (1 - above[:, None])).astype(F)
    quills = wings * smooth(-z, 0.0, 0.2)
    p.tint(quills * (noise(p.v, 40, 5) > 0.02), "#2c2824", 0.35)
    near = smooth(-np.linalg.norm((seen - vec((0, 0.86, 0.42))) * vec((0.8, 1, 1)), axis=1), -0.2, -0.14)
    p.tint(near * (p.pull("Head|Mouth") > 0.3), face_, 0.95)
    beak_ = (z > 0.46) & (y > 0.8) & (p.pull("Head|Mouth") > 0.5)
    shins = p.pull("Calf|HorseLink|Foot|Toe") * (y < 0.17) > 0.4
    p.tint(beak_ * 1.0, "#2c2420").tint(shins * 1.0, legs)
    p.bare(beak_, horn("#ffffff", 0.34)).bare(shins, Mat("#ffffff", rough=0.5, fuzz=0, stuff="scales"))
    p.shift(shift)
    for own, bone in m.bones.items():
        bone.at = bone.at + (vec(shift) if own != "root" else 0)
    look(m, p, iris="#140e0a", white="#140e0a", pupil=46, ring=80, lid=hide(face_, 0.6), rim=hide("#2c2420", 0.5), ways=_ways(0.05, 0.35), looks=("open", "wide"))
    return m, p


@toy
def bluebird() -> Model:
    m, p = _songbird("bluebird", 40, "#2c5cac", "#b4602c", "#e4dccc", "#2c5498", "#2c2420")
    open_wings(m, p, 0.85, quill("#2c4c8c"), quill("#3c6cbc"), quill("#a8a49c"))
    m.pose("b", neck=(-14, 0, 0), head=(-12, 0, 6), jaw=(20, 0, 0), tail1=(-8, 0, 0))
    m.traits["flutters"] = 9.5
    return m


@toy
def robin_flag() -> Model:
    """A robin beside a flag as tall as a post, which goes down when the race begins."""
    k = 0.56
    m, p = _songbird("robin-flag", 34, "#6c5c44", "#c05820", "#dcd4c4", "#c05820", "#4c3428", k, (0.12, 0, 0.1))
    x, z = -0.22, -0.02
    flag = m.bone("flag", (x, 0.02, z), "root")
    m.solid(flag, timber("#a07848"), rod([(x, 0.0, z), (x, 1.0, z)], 0.0095, 10, 1), sphere(0.014, 10).moved((x, 1.005, z)))
    n, r = 25, 13
    u, t = np.meshgrid(np.linspace(0, 1, n), np.linspace(0, 1, r), indexing="ij")
    wave = 0.03 * np.sin(u * 7) * u**0.6
    v = np.stack([x - 0.008 - 0.34 * u, 0.98 - 0.24 * t - 0.035 * u, z + wave], axis=-1).reshape(-1, 3)
    f = np.array([q for a in range(n - 1) for b_ in range(r - 1) for q in ((a * r + b_, (a + 1) * r + b_, a * r + b_ + 1), (a * r + b_ + 1, (a + 1) * r + b_, (a + 1) * r + b_ + 1))])
    who = np.array([(a // 6 + b_ // 4) % 2 for a in range(n - 1) for b_ in range(r - 1) for _ in (0, 1)])
    normal = unit(np.stack([0.2 * np.cos(u * 7), np.zeros_like(u), np.ones_like(u)], axis=-1).reshape(-1, 3)).astype(F)
    for colour, half in (("#a42c24", 1), ("#e4dccb", 0)):
        m.solid(flag, fabric(colour), Solid(v.astype(F), normal, f[who == half]), Solid((v - normal * 0.002).astype(F), -normal, f[who == half][:, ::-1]))
    open_wings(m, p, 0.85 * k, quill("#4c3c2a"), quill("#6c5a44"), quill("#a89c88"))
    m.pose("b", flag=(0, 0, 58), neck=(-14, 0, 0), head=(-12, 0, 0), jaw=(20, 0, 0))
    return m


@toy
def puddle_duck() -> Model:
    """A duckling, in a puddle."""
    m, p = _fowl("puddle-duck", "mallard", 36, Mat("#ffffff", rough=0.95, fuzz=0.8, stuff="fleece", hair=0.034))
    head_, legs = p.pull("Head|Mouth"), p.pull("Calf|Foot|Toe")
    trunk = np.clip(1 - p.pull("Head|Mouth|Neck1|Neck2|Neck3|Calf|Foot|Toe"), 0, 1)
    mouth = (head_ > 0.5) & (p.v[:, 2] > 0.385) & (p.rgb[:, 0] > p.rgb[:, 2] * 1.25)
    # The neck shrinks, the body becomes round, and the head stays the size it was, which makes it a baby's.
    top = p.at("Head$").copy()
    p.shape(trunk, (0, 0.38, 0.06), (0.82, 0.86, 0.5))
    for i, pattern in enumerate(("Neck$", "Neck1$", "Neck2$", "Neck3$", "Head|Mouth")):
        p.v = p.v - (p.pull(pattern)[:, None] * vec((0, 0.055 * (i + 0.6), 0.022 * i))).astype(F)
    p.shape(head_, tuple(top - vec((0, 0.25, 0.09))), (1.42, 1.36, 1.08))
    eye_ = top - vec((0, 0.25, 0.09))
    p.eyes[:, :3] = eye_ + (p.eyes[:, :3] - vec((0, 0.253, 0.088)) - eye_) * vec((1.42, 1.36, 1.08))
    p.eyes[:, 3] *= 1.65
    y, z = p.v[:, 1], p.v[:, 2]
    gold = np.array(Mat("#e8c050").rgb) * (0.9 + 0.2 * noise(p.v, 14, 3))[:, None]
    p.rgb = gold.astype(F)
    crown = smooth(p.n[:, 1], 0.55, 0.85) * smooth(y, 0.4, 0.5) * (1 - mouth)
    p.tint(crown, "#8c6c34", 0.6)
    p.tint(mouth * 1.0, "#c08848").tint(legs * (y < 0.2), "#b87838")
    p.bare(mouth, Mat("#ffffff", rough=0.34, fuzz=0)).bare((legs > 0.5) & (y < 0.19), Mat("#ffffff", rough=0.46, fuzz=0, stuff="scales"))
    p.long = np.where(mouth, 0, np.where((legs > 0.5) & (y < 0.19), 0, 0.034 * (1 - 0.45 * head_)))
    look(m, p, iris="#1c120c", white="#1c120c", pupil=46, ring=76, lid=Mat("#c8a050", rough=0.8, stuff="skin"), rim=hide("#4c3420", 0.5), ways=_ways(0.05, 0.45), looks=("open", "wide"))
    a = np.linspace(0, 2 * np.pi, 73)[:-1]
    edge = 0.42 + 0.045 * np.sin(a * 3 + 1) + 0.03 * np.sin(a * 5 + 2.2) + 0.012 * np.sin(a * 11)
    ring_ = np.stack([np.sin(a) * edge, np.zeros(72), np.cos(a) * edge * 0.72 + 0.02], axis=1)
    pool = np.concatenate([[(0, 0.004, 0.02)], ring_ * vec((0.97, 1, 0.97)) + vec((0, 0.004, 0)), ring_])
    k_ = np.arange(72)
    n_ = np.concatenate([np.tile(vec((0, 1, 0)), (73, 1)), unit(ring_ * vec((1, 0, 1)) + vec((0, 0.3, 0)))])
    wet = np.concatenate([np.stack([np.zeros(72, int), 1 + k_, 1 + (k_ + 1) % 72], 1), np.stack([1 + k_, 73 + k_, 73 + (k_ + 1) % 72], 1), np.stack([1 + k_, 73 + (k_ + 1) % 72, 1 + (k_ + 1) % 72], 1)])
    m.solid("root", Mat("#2c3432", rough=0.02, metal=0.1, fuzz=0), Solid(pool.astype(F), n_.astype(F), wet))
    splash = m.bone("splash", (0, 0.02, 0))
    drops(m, splash, [(math.sin(a) * 0.36, 0.1 + 0.08 * (i % 3), math.cos(a) * 0.28) for i, a in enumerate(np.linspace(0, 6.28, 26, endpoint=False))], 0.011)
    m.only("b", splash)
    m.pose("b", body=dict(t=(0, 0.03, 0)), neck=(-10, 0, 0), head=(-10, 0, 6), jaw=(18, 0, 0), legL=(-24, 0, 0))
    return m


@toy
def chick() -> Model:
    """A chick of a few days old: a large head on a ball of down, and no tail to speak of."""
    m, p = _fowl("chick", "sparrow", 40, Mat("#ffffff", rough=0.95, fuzz=0.8, stuff="fleece", hair=0.05))
    x, y, z = p.v.T
    legs = p.pull("Calf|HorseLink|Foot|Toe") * (y < 0.17) > 0.4
    head_ = p.pull("Head|Mouth")
    beak_ = (z > 0.475) & (y > 0.8) & (head_ > 0.5)
    trunk = np.clip(1 - head_ - p.pull("Calf|HorseLink|Foot|Toe"), 0, 1)
    p.shape(p.pull("Tail"), tuple(p.at("Tail")), (0.5, 0.5, 0.12))
    long = np.clip(-(p.v[:, 2] + 0.12), 0, 1)
    p.v = p.v + np.stack([0 * long, 0 * long, long * 0.68 * trunk], axis=1).astype(F)
    p.shape(trunk, (0, 0.46, 0.08), (1.25, 1.0, 0.86)).thin("Calf|HorseLink|Foot|Toe", 1.35)
    at = p.at("Head$").copy()
    p.shape(head_, tuple(at), (1.22, 1.16, 1.05))
    p.eyes[:, :3] = at + (p.eyes[:, :3] - at) * vec((1.22, 1.16, 1.05))
    p.eyes[:, 3] *= 1.2
    p.rgb = (np.array(Mat("#ecc044").rgb) * (0.88 + 0.24 * noise(p.v, 12, 3))[:, None]).astype(F)
    p.tint(beak_ * 1.0, "#d89858").tint(legs * 1.0, "#d08c4c")
    p.bare(beak_, Mat("#ffffff", rough=0.34, fuzz=0)).bare(legs, Mat("#ffffff", rough=0.5, fuzz=0, stuff="scales"))
    p.long = np.where(beak_ | legs, 0, 0.05 * (1 - 0.45 * head_))
    look(m, p, iris="#1c120c", white="#1c120c", pupil=46, ring=78, lid=hide("#d8b060", 0.6), rim=hide("#4c3420", 0.5), ways=_ways(0.05, 0.4), looks=("open", "wide"))
    m.pose("b", neck=(-12, 0, 0), head=(-10, 0, 0), jaw=(22, 0, 0), foldL=(0, 0, 40), foldR=(0, 0, -40))
    return m
