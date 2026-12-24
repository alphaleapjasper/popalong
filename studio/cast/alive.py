"""Real animals: bodies modelled or scanned from life by other people (see studio/beasts.py), with coats grown in the studio."""
from __future__ import annotations

from kinds import *  # noqa: F403
from pelt import Pelt, look, noise, pelt, smooth
from workshop import toy

CLEAR = Mat("#ffffff", rough=0.4, fuzz=0, stuff="leather")

# --- dogs, and their relations -------------------------------------------------------------------

DOG_BONES = [
    ("body", ""), ("torso", "COG|pelvis|spine|chest|corrective|breathe|root"), ("neck", "neck_"), ("neck.head", "head_jnt|nose|nostril|eye|brow|_lid|squint|upperlip|mouth_corner|whisker"),
    ("head.jaw", "jaw|tongue|lower_lip"), ("head.earL", "L_ear"), ("head.earR", "R_ear"),
    ("armL", "L_clavicle|L_shoulder"), ("armL.elbowL", "L_elbow|L_wrist|L_hand|LF_"), ("armR", "R_clavicle|R_shoulder"), ("armR.elbowR", "R_elbow|R_wrist|R_hand|RF_"),
    ("legL", "L_hip|l_leg"), ("legL.kneeL", "L_knee|L_ankle|L_foot|LB_"), ("legR", "R_hip|r_leg"), ("legR.kneeR", "R_knee|R_ankle|R_foot|RB_"),
    ("tail1", "tail_[123]_"), ("tail1.tail2", "tail_"),
]
DOG_PIVOTS = {"armL": "L_shoulder", "armR": "R_shoulder", "torso": "spine_1", "legL": "L_hip", "legR": "R_hip"}
HEAD, FEET, SHINS = "head_jnt|jaw|nose|nostril|eye|brow|_lid|squint|lip|mouth|tongue|ear|whisker", "hand|foot|toes|pinkie|ring|_mid_|index", "elbow|wrist|knee|ankle"


class Dog:
    """One of the family: its body, and the places on it that a coat is painted by."""

    def __init__(self, name: str, found: str, yaw: float, hair: Mat) -> None:
        self.m = Model(name, yaw=yaw)
        self.p = p = pelt(self.m, found, DOG_BONES, hair, pivots=DOG_PIVOTS)
        self.m.traits["quad"] = 1
        self.old = p.rgb.copy()
        self.q = p.turned("head_jnt", on="nose|nostril")
        self.face = p.pull(HEAD)
        self.ear = p.pull("_ear")
        self.feet, self.shins = p.pull(FEET), p.pull(SHINS)
        self.tail = p.pull("tail_")
        self.tip = p.along([f"tail_{i}_" for i in range(1, 8)]) * self.tail
        spine = unit(p.at("neck_base") - p.at("spine_1"))
        down = np.cross(spine, vec((1, 0, 0)))
        self.under = p.n @ (down if down[1] < 0 or down[2] > 0.5 else -down)
        self.grain = noise(p.v, 24, 3)
        # Bare black skin: the nose, the lips and the pads of its feet.
        dark = self.old.max(axis=1) < 0.36
        self.black = dark & ((self.face > 0.5) & (self.ear < 0.3) | (self.feet > 0.5))

    def paint(self, back: str, belly: str, *, blend: tuple[float, float] = (0.0, 0.6), deep: str | None = None, streak: float = 0.4) -> "Dog":
        p = self.p
        p.rgb = np.tile(np.array(Mat(back).rgb, dtype=F), (len(p.v), 1)) * (0.9 + 0.34 * self.grain)[:, None]
        if deep:
            p.tint(smooth(-self.under, 0.35, 0.95) * (1 - self.face * 0.6) + smooth(self.grain, 0.1, 0.4) * streak, deep, 0.85)
        p.tint(smooth(self.under, *blend) * (1 - self.shins) * (1 - self.feet), belly)
        return self

    def finish(self, iris: str, looks: tuple[str, str], *, side: float = 24, lid: str = "#1c1612", whiskers_: str = "#2c2622", pupil: float = 26) -> Model:
        m, p = self.m, self.p
        p.rgb[self.black] = np.array(Mat("#1a1615").rgb) * (0.8 + self.old[self.black][:, :1])
        p.bare(self.black, Mat("#ffffff", rough=0.32, fuzz=0, stuff="leather"))
        rim = np.zeros(len(p.v))
        for x, y, z, r in p.eyes:
            rim = np.maximum(rim, smooth(-np.linalg.norm(p.v - vec((x, y, z)), axis=1), -r * 1.28, -r * 1.02))
        p.tint(rim, "#17120f")
        look(m, p, iris=iris, pupil=pupil, ring=62, size=0.97, side=side, up=2, lid=Mat(lid, rough=0.6, fuzz=0.2, stuff="skin"), looks=looks, socket=True)
        nose = p.nose("nose|nostril")
        r = np.random.default_rng(4)
        wide = np.linalg.norm(p.eyes[0, :3] - p.eyes[1, :3])
        for s in (1, -1):
            for i in range(6):
                a = nose + p.face @ (vec((s * 0.24, -0.2 - 0.07 * (i % 3), -0.36 - 0.06 * i)) * wide)
                b = a + p.face @ unit(vec((s, r.uniform(-0.5, 0.1), r.uniform(-0.7, 0.0)))) * r.uniform(0.5, 0.9) * wide
                m.solid("head", Mat(whiskers_, rough=0.4, fuzz=0), rod([a, (a + b) / 2 + vec((0, 0.004, 0)), b], [0.0012, 0.0008, 0.0003], 4, 6))
        return m


def _fox(name: str, found: str, looks: tuple[str, str], yaw: float) -> Dog:
    """A red fox: a finer, narrower dog with big ears, black stockings and a brush."""
    d = Dog(name, found, yaw, coat("#a8521e", 0.03))
    p, q = d.p, d.q
    body = p.pull("COG|pelvis|spine|chest|corrective|breathe|root|neck_|clavicle|shoulder|hip")
    p.shape(body, p.at("spine_1"), (0.76, 1, 1))
    p.thin("elbow|wrist|hand|knee|ankle|foot", 0.76)
    p.thin("tail_", 1.3)
    muzzle = smooth(q[:, 2], 0.1, 0.8) * d.face * (1 - d.ear)
    centre = (p.eyes[0, :3] + p.eyes[1, :3]) / 2
    p.shape(muzzle, centre + p.face @ vec((0, -0.045, 0.03)), (0.62, 0.72, 1.32), p.face)
    p.shape(d.face * (1 - muzzle) * (1 - d.ear), centre, (0.88, 0.94, 1), p.face)
    for side in "LR":
        p.shape(p.pull(f"{side}_ear"), p.at(f"{side}_ear_base"), (1.35, 1.75, 1.2), p.face)
    d.paint("#ac5420", "#e8dccb", blend=(0.25, 0.75), deep="#7c3818", streak=0.35)
    p.tint(d.shins * smooth(-p.v[:, 1], -0.3, -0.1) + d.feet, "#1c1410").tint(d.shins * 0.55, "#4c2814", 0.6)
    ears = d.ear * smooth(-(p.n @ p.face[:, 2]), -0.2, 0.25)
    p.tint(ears, "#1a1310").tint(d.ear * smooth(p.n @ p.face[:, 2], 0.15, 0.5), "#d8c8b4", 0.85)
    # White from the lips over the cheeks and down the throat, with a dark line from each eye to the muzzle.
    white = d.face * (1 - d.ear) * smooth(-q[:, 1] - 0.34 + 0.42 * np.clip(np.abs(q[:, 0]) - 0.35, 0, 1) - 0.1 * np.clip(q[:, 2], 0, 2), 0.02, 0.16)
    p.tint(white, "#efe6d8").tint(p.pull("neck_") * smooth(d.under, 0.05, 0.5), "#efe6d8")
    line = np.abs(np.abs(q[:, 0]) - 0.3 + 0.06 * q[:, 2]) < 0.07
    p.tint(line * (q[:, 2] > 0.3) * (q[:, 2] < 1.1) * (q[:, 1] < -0.12) * (q[:, 1] > -0.42) * d.face, "#4c2c1c", 0.6)
    p.tint(d.tail * smooth(d.tip, 0.35, 0.7), "#5c2c16", 0.7).tint(d.tail * smooth(d.tip + 0.05 * d.grain, 0.8, 0.9), "#f2ebe0")
    p.long = 0.03 - 0.021 * d.face - 0.014 * d.shins - 0.02 * d.feet + 0.075 * d.tail * smooth(d.tip, 0.0, 0.3) + 0.018 * p.pull("neck_") + 0.012 * d.ear
    return d


@toy
def fox() -> Model:
    m = _fox("fox", "dog-sit", ("open", "wide"), 30).finish("#a8681c", ("open", "wide"))
    m.pose("b", neck=(-6, 0, 0), head=(-4, 14, 6), earL=(-10, 0, 0), earR=(8, 0, 0))
    return m


@toy
def fox_hungry() -> Model:
    m = _fox("fox-hungry", "dog-sit", ("open", "soft"), 34).finish("#a8681c", ("open", "soft"))
    m.pose("a", neck=(-12, 0, 0), head=(-16, 0, 0))
    m.pose("b", neck=(-18, 0, 0), head=(-22, 0, 4), jaw=(10, 0, 0))
    return m


@toy
def fox_jump() -> Model:
    m = _fox("fox-jump", "dog-leap", ("wide", "cross"), 56).finish("#a8681c", ("wide", "cross"))
    m.pose("a", body=dict(t=(0, 0.04, 0)))
    m.pose("b", body=dict(t=(0, 0.16, 0)), armL=(-16, 0, 0), armR=(-8, 0, 0), legL=(10, 0, 0), legR=(16, 0, 0), jaw=(14, 0, 0))
    return m


@toy
def fox_fall() -> Model:
    m = _fox("fox-fall", "dog-lie", ("worry", "shut"), 48).finish("#a8681c", ("worry", "shut"))
    m.pose("a", head=(10, 0, 10), earL=(-20, 0, -30), earR=(-14, 0, 24))
    m.pose("b", neck=(8, 0, 0), head=(12, 0, -12), earL=(-24, 0, -34), earR=(-20, 0, 30))
    return m


@toy
def fox_cross() -> Model:
    m = _fox("fox-cross", "dog-stand", ("cross", "half"), -52).finish("#a8681c", ("cross", "half"))
    m.pose("a", neck=(0, 24, 0), head=(4, 26, 0), earL=(-22, 0, 0), earR=(-22, 0, 0))
    m.pose("b", neck=(-4, -10, 0), head=(-6, -8, 0), tail1=(0, 16, 0))
    return m


@toy
def fox_happy() -> Model:
    m = _fox("fox-happy", "dog-sit", ("soft", "wide"), 26).finish("#a8681c", ("soft", "wide"))
    m.pose("a", jaw=(8, 0, 0))
    m.pose("b", jaw=(16, 0, 0), head=(-6, 0, 10), tail1=(0, 18, 0))
    return m


@toy
def wolf() -> Model:
    """A grey wolf: longer in the leg and the muzzle, with a thick ruff."""
    d = Dog("wolf", "dog-stalk", 50, coat("#6c6458", 0.04))
    p, q = d.p, d.q
    muzzle = smooth(q[:, 2], 0.1, 0.8) * d.face * (1 - d.ear)
    centre = (p.eyes[0, :3] + p.eyes[1, :3]) / 2
    p.shape(muzzle, centre + p.face @ vec((0, -0.045, 0.03)), (0.84, 0.9, 1.42), p.face)
    p.shape(p.pull("COG|pelvis|spine|chest|corrective|breathe|root|hip"), p.at("spine_1"), (0.84, 1, 1))
    p.thin("elbow|wrist|knee|ankle", 0.86)
    for side in "LR":
        p.shape(p.pull(f"{side}_ear"), p.at(f"{side}_ear_base"), (1.05, 1.24, 1.05), p.face)
    d.paint("#7c7264", "#c2b49c", blend=(0.1, 0.7), deep="#35312d", streak=0.6)
    p.tint(d.shins + d.feet, "#a8947c", 0.75).tint(d.ear * smooth(-(p.n @ p.face[:, 2]), -0.2, 0.3), "#5c4c3c", 0.7)
    cheeks = d.face * (1 - d.ear) * smooth(-q[:, 1] - 0.3 + 0.3 * np.clip(np.abs(q[:, 0]) - 0.3, 0, 1), 0.0, 0.18)
    p.tint(cheeks, "#d8cbb4").tint(d.face * (np.abs(q[:, 0]) < 0.24) * (q[:, 2] > 0.2) * (q[:, 1] > -0.7), "#4c443c", 0.6)
    p.tint(d.tail * smooth(d.tip, 0.72, 0.9), "#221d1a")
    p.long = 0.042 - 0.032 * d.face - 0.024 * d.shins - 0.032 * d.feet + 0.04 * p.pull("neck_") + 0.04 * d.tail
    m = d.finish("#c89a34", ("cross", "wide"))
    m.pose("a", jaw=(6, 0, 0))
    m.pose("b", neck=(-10, 0, 0), head=(-6, 0, 0), jaw=(24, 0, 0), earL=(-26, 0, 0), earR=(-26, 0, 0))
    return m


@toy
def sheepdog() -> Model:
    """A border collie, sitting to attention."""
    d = Dog("sheepdog", "dog-sit", 32, coat("#1c1a1a", 0.05))
    p, q = d.p, d.q
    d.paint("#1e1b1b", "#ece6dc", blend=(0.3, 0.6), streak=0)
    collar = p.pull("neck_mid|neck_base|neck_fat") * smooth(p.pull("neck_mid|neck_base|neck_fat"), 0.45, 0.7)
    p.tint(collar, "#f2ede4").tint(smooth(d.under, 0.1, 0.4) * p.pull("chest|neck|clavicle"), "#f2ede4")
    p.tint(d.feet + d.shins * smooth(-p.v[:, 1], -0.28, -0.16), "#efe9df").tint(d.tail * smooth(d.tip, 0.7, 0.85), "#f2ede4")
    blaze = d.face * (1 - d.ear) * smooth(-(np.abs(q[:, 0]) - 0.13 - 0.34 * smooth(q[:, 2], 0.3, 0.9)), -0.03, 0.05) * (q[:, 1] < 0.9)
    p.tint(blaze, "#f2ede4")
    for side, s in (("L", 1), ("R", -1)):  # Ears that fold over at the tips.
        p.shape(p.pull(f"{side}_ear"), p.at(f"{side}_ear_base"), (1.1, 0.8, 1.1), p.face)
    p.long = 0.05 - 0.04 * d.face - 0.024 * d.shins - 0.034 * d.feet + 0.03 * p.pull("neck_|chest") + 0.04 * d.tail + 0.012 * d.ear
    m = d.finish("#6c3c18", ("open", "wide"))
    m.pose("a", jaw=(10, 0, 0))
    m.pose("b", jaw=(20, 0, 0), head=(-8, 0, 8), tail1=(0, 20, 0))
    return m


@toy
def dalmatian() -> Model:
    d = Dog("dalmatian", "dog-sit", 28, coat("#f0ece4", 0.007))
    p, q = d.p, d.q
    p.shape(p.pull("COG|pelvis|spine|chest|corrective|breathe|root|neck_|hip|clavicle|shoulder"), p.at("spine_1"), (0.76, 1, 0.94))
    p.thin("elbow|wrist|knee|ankle", 0.86).thin("tail_", 0.3)
    muzzle = smooth(q[:, 2], 0.1, 0.8) * d.face * (1 - d.ear)
    centre = (p.eyes[0, :3] + p.eyes[1, :3]) / 2
    p.shape(muzzle, centre + p.face @ vec((0, -0.045, 0.03)), (0.92, 1.04, 1.36), p.face)
    d.paint("#efebe3", "#f4f1ea", streak=0)
    # Every spot is round, black, and in a place of its own.
    r = np.random.default_rng(11)
    spots = p.v[r.choice(len(p.v), 240, replace=False)]
    size = r.uniform(0.012, 0.03, len(spots))
    far = np.min(np.linalg.norm(p.v[:, None] - spots[None], axis=2) / size[None] * (1 + 0.16 * noise(p.v, 60, 2))[:, None], axis=1)
    p.tint(smooth(-far, -1.15, -0.9) * (1 - d.tail * 0.3) * (1 - smooth(q[:, 2], 0.5, 0.9) * d.face), "#16130f")
    p.tint(d.ear, "#1a1613")
    p.long = 0.008 - 0.003 * d.face
    m = d.finish("#5c3416", ("open", "wide"))
    for which in "ab":  # Drooping ears.
        m.pose(which, earL=(10, 0, -96), earR=(10, 0, 96))
    m.pose("a", jaw=(8, 0, 0))
    m.pose("b", jaw=(18, 0, 0), head=(-8, 0, 8), tail1=(0, 24, 0))
    return m


@toy
def dog() -> Model:
    """The farm dog, in the coat the real one has."""
    d = Dog("dog", "dog-stand", 46, coat("#b07c3c", 0.034))
    p = d.p
    p.grade((1.16, 1.06, 0.92), 1.18)
    p.long = 0.034 - 0.024 * d.face - 0.018 * d.shins - 0.026 * d.feet + 0.012 * p.pull("neck_") + 0.03 * d.tail
    m = d.finish("#5c3416", ("open", "wide"))
    m.pose("a", jaw=(6, 0, 0))
    m.pose("b", jaw=(20, 0, 0), neck=(-8, 0, 0), head=(-6, 0, 0), tail1=(0, 18, 0))
    return m
