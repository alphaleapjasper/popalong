"""Real animals: bodies modelled or scanned from life by other people (see studio/beasts.py), with coats grown in the studio."""
from __future__ import annotations

import math
import re

import frames
from fable import _below, _grey_mouse, _hare
from found import CHROME, PANE, RUBBER, gloss
from kinds import *  # noqa: F403
from pelt import FOUND, Pelt, look, noise, pelt, smooth
from stance import Posture, fitting, hold
from workshop import toy

CLEAR = Mat("#ffffff", rough=0.4, fuzz=0, stuff="leather")

# --- dogs, and their relations -------------------------------------------------------------------

HEAD, FEET, SHINS = "head_jnt|jaw|nose|nostril|eye|brow|_lid|squint|lip|mouth|tongue|ear|whisker", "hand|foot|toes|pinkie|ring|_mid_|index", "elbow|wrist|knee|ankle"


class Dog:
    """One of the family: its body, and the places on it that a coat is painted by."""

    def __init__(self, name: str, stance: str, yaw: float, hair: Mat) -> None:
        self.m = Model(name, yaw=yaw)
        self.p = p = pelt(self.m, "dog-stand", frames.DOG.groups, hair, scale=fitting(stance, "dog-stand"), pivots=frames.DOG.pivots)
        self.m.traits |= {"quad": 1, "habit": "wolf" if name == "wolf" else "fox" if name.startswith("fox") else "dog"}
        hold(self.m, stance, "dog-stand")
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


def _fox(name: str, stance: str, looks: tuple[str, str], yaw: float) -> Dog:
    """A red fox: a finer, narrower dog with big ears, black stockings and a brush."""
    d = Dog(name, stance, yaw, coat("#a8521e", 0.03))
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


# --- cats ----------------------------------------------------------------------------------------

class Cat:
    """A lioness, made into one of her cousins."""

    def __init__(self, name: str, found: str, stance: str, yaw: float, hair: Mat) -> None:
        self.m = Model(name, yaw=yaw)
        self.p = p = pelt(self.m, found, frames.LION.groups, hair, scale=fitting(stance, found), pivots=frames.LION.pivots)
        self.m.traits |= {"quad": 1, "habit": {"tiger-angry": "lion", "raccoon": "raccoon"}.get(name, "cat")}
        hold(self.m, stance, found)
        self.old = p.rgb.copy()
        self.whisker = (np.abs(p.rgb * 255 - vec((211, 205, 200))) < 1.5).all(axis=1)
        self.face, self.ear = p.pull("Cabeca|Maxilar|Orelha"), p.pull("Orelha")
        mine = p.v[(~self.whisker) & (self.face > 0.5)]
        self.nose = mine[mine[:, 2].argmax()]
        self.q = p.turned("Cabeca", nose=self.nose)
        self.feet, self.shins = p.pull(r"Mao\d|Pe\."), p.pull("Antebraco|Canela|Metatarso")
        self.tail = p.pull("Rabo")
        self.tip = p.along([f"Rabo{i}(_|$)" for i in range(1, 11)]) * self.tail
        spine = unit(p.at("Pescoco1") - p.at("Coluna2"))
        down = np.cross(spine, vec((1, 0, 0)))
        self.under = p.n @ (down if down[1] < 0 or down[2] > 0.5 else -down)
        self.grain = noise(p.v, 24, 3)
        #: How far along its body, from its hips to its shoulders.
        a, b = p.at("Coluna1"), p.at("Coluna4")
        self.length = (p.v - a) @ (b - a) / ((b - a) @ (b - a))
        self.mouth = (self.old[:, 0] > self.old[:, 1] * 1.62) & (self.face > 0.5) & (self.q[:, 2] > 0.2)

    def finish(self, iris: str, looks: tuple[str, str], *, size: float = 1.12, nose: str = "#7c4a40", side: float = 28, pupil: float = 18) -> Model:
        m, p = self.m, self.p
        p.bare(self.whisker, Mat("#e8e2d8", rough=0.4, fuzz=0))
        p.rgb[self.whisker] = np.array(Mat("#e8e2d8").rgb)
        p.rgb[self.mouth] = self.old[self.mouth]
        p.bare(self.mouth, Mat("#ffffff", rough=0.28, fuzz=0, stuff="leather"))
        pad = np.linalg.norm((p.v - self.tip_of_nose()) * vec((0.75, 1, 1)), axis=1) < 0.024
        p.tint(pad, nose).bare(pad, Mat("#ffffff", rough=0.34, fuzz=0, stuff="leather"))
        look(m, p, iris=iris, pupil=pupil, ring=60, size=size, side=side, up=6, lid=Mat("#3c2c20", rough=0.7, fuzz=0.2, stuff="skin"), looks=looks)
        return m

    def tip_of_nose(self) -> np.ndarray:
        mine = self.p.v[(~self.whisker) & (self.face > 0.5)]
        return mine[((mine - self.p.at("Cabeca")) @ self.p.face[:, 2]).argmax()]

    def bands(self, count: float, *, warp: float = 0.6, thin: float = 0.42, legs: float = 9.0) -> np.ndarray:
        """Stripes: down its flanks, round its legs and its tail, and across its forehead."""
        p = self.p
        wander = warp * noise(p.v * vec((1, 0.4, 1)), 4, 5) + 0.09 * noise(p.v, 14, 2)
        ring = lambda t: np.abs(((t % 1) + 1) % 1 - 0.5) * 2  # noqa: E731
        flank = smooth(ring(self.length * count + wander * 2.2), 1 - thin, 1 - thin * 0.45)
        # Every stripe tapers off towards the belly.
        flank *= smooth(-self.under + 0.3 * noise(p.v, 7, 3), -0.8, -0.35)
        leg = smooth(ring(p.v[:, 1] * legs + wander), 0.62, 0.86) * smooth(np.abs(p.n[:, 0]), 0.2, 0.6)
        tail = smooth(ring(self.tip * 7 + 0.2), 0.45, 0.62)
        q = self.q
        brow = smooth(ring(q[:, 1] * 2.6 + 1.3 * np.abs(q[:, 0]) + wander * 0.5), 0.56, 0.8) * (q[:, 1] > 0.3) * smooth(q[:, 2], -1.6, -0.2)
        cheek = smooth(ring(np.abs(q[:, 0]) * 1.7 - q[:, 1] * 0.9 + wander * 0.4), 0.62, 0.84) * (np.abs(q[:, 0]) > 0.75) * (q[:, 1] < 0.3)
        body = p.pull("Coluna|root|Pescoco|Clavicula|Braco|Femur")
        return np.clip(body * flank + (self.shins + 0.5 * p.pull("Femur|Braco")) * leg + self.tail * tail + self.face * (1 - self.ear) * np.maximum(brow, cheek), 0, 1)


def _house_cat(name: str, back: str, dark: str, pale: str, looks: tuple[str, str], *, iris: str, yaw: float, young: float = 1.0) -> Cat:
    """A cat is a small lioness with a round face, great big eyes and tall ears."""
    d = Cat(name, "cat-stand", "cat-sit", yaw, coat(back, 0.026))
    p, q = d.p, d.q
    centre = (p.eyes[0, :3] + p.eyes[1, :3]) / 2
    muzzle = smooth(q[:, 2], 0.05, 1.0) * d.face * (1 - d.ear)
    p.shape(muzzle, centre + p.face @ vec((0, -0.02, 0)), (0.8, 0.8, 0.62), p.face)
    p.thin("Antebraco|Mao|Canela|Metatarso", 0.72)
    p.shape(p.pull("Coluna|root|Clavicula|Braco|Pescoco|Femur"), p.at("Coluna2"), (0.8, 1, 1))
    grown = 1.42 * young
    neck_ = p.at("Pescoco3")
    p.shape(d.face, neck_, (grown,) * 3)
    p.eyes[:, :3] = neck_ + (p.eyes[:, :3] - neck_) * grown
    p.eyes[:, 3] *= grown * 1.3
    p.seat(0.34)
    d.nose = neck_ + (d.nose - neck_) * grown
    for side in "LR":
        at = neck_ + (p.at(rf"Orelha\.{side}") - neck_) * grown
        p.shape(p.pull(rf"Orelha\.{side}"), at, (0.94, 1.28, 1.0), p.face)
    p.rgb = np.tile(np.array(Mat(back).rgb, dtype=F), (len(p.v), 1)) * (0.92 + 0.3 * d.grain)[:, None]
    p.tint(d.bands(9, thin=0.55, warp=0.3), dark, 0.92)
    white = np.clip(smooth(d.under, 0.3, 0.7) * p.pull("Coluna4|Pescoco|Clavicula|Coluna3") + d.feet + d.face * (1 - d.ear) * smooth(-np.hypot(q[:, 0] * 0.95, (q[:, 1] + 0.86) * 0.95), -0.6, -0.42) * (q[:, 2] > 0.0), 0, 1)
    p.tint(white, pale).tint(d.ear * smooth(p.n @ p.face[:, 2], 0.3, 0.7), "#d0a090", 0.7)
    p.long = 0.028 - 0.018 * d.face - 0.012 * d.shins - 0.016 * d.feet + 0.02 * d.tail + 0.012 * p.pull("Pescoco")
    p.thin("Rabo", 1.15)
    return d


@toy
def cat() -> Model:
    """The ginger cat on the farm."""
    m = _house_cat("cat", "#b87434", "#6c3410", "#efe6d8", ("open", "wide"), iris="#8c9c34", yaw=30).finish("#96a03c", ("open", "wide"), size=1.0, nose="#c08478", pupil=20, side=22)
    m.pose("b", head=(-6, 0, 10), armR=(-34, 0, 0), tail1=(0, 14, 0))
    return m


@toy
def kitten() -> Model:
    """A grey tabby, not nearly as brave as it thought."""
    m = _house_cat("kitten", "#8c867c", "#3c3834", "#ece6dc", ("worry", "wide"), iris="#7c9c9c", yaw=18, young=1.16).finish("#88a49c", ("worry", "wide"), size=1.06, nose="#b87c74", pupil=24)
    m.pose("a", head=(12, 0, -4))
    m.pose("b", head=(-8, 0, 6), jaw=(16, 0, 0), armL=(-28, 0, 0))
    return m


@toy
def raccoon() -> Model:
    """The same body again, in grey, with a mask, a short face and rings round a thick tail."""
    d = _house_cat("raccoon", "#84786a", "#5c5248", "#d8ccb8", ("open", "shut"), iris="#24160e", yaw=24)
    p, q = d.p, d.q
    grey = np.array(Mat("#867a6c").rgb) * (0.8 + 0.55 * d.grain)[:, None]
    p.rgb = grey.astype(F)
    p.tint(smooth(d.under, 0.2, 0.7) * p.pull("Coluna4|Pescoco|Clavicula|Coluna3|Coluna2") * 0.8, "#c8bca4", 0.6)
    p.tint(d.feet + 0.8 * d.shins, "#2c2420", 0.85)
    face_ = d.face * (1 - d.ear)
    brow = face_ * smooth(-np.abs(q[:, 1] - 0.52), -0.34, -0.2) * smooth(q[:, 2], -0.9, -0.3)
    muzzle = face_ * smooth(-np.hypot(q[:, 0] * 0.9, (q[:, 1] + 0.9) * 0.9), -0.68, -0.5) * (q[:, 2] > -0.2)
    mask = face_ * smooth(-np.abs(q[:, 1] + 0.05 + 0.22 * np.abs(q[:, 0])), -0.42, -0.26) * smooth(-np.abs(q[:, 0]), -1.75, -1.4) * smooth(q[:, 2], -1.2, -0.6)
    p.tint(brow, "#e4dac8", 0.9).tint(muzzle, "#e4dac8", 0.9).tint(mask, "#1c1614", 0.94)
    p.tint(face_ * (np.abs(q[:, 0]) < 0.13) * (q[:, 1] > 0.0) * (q[:, 1] < 1.2) * (q[:, 2] > -0.4), "#2c2420", 0.7)
    p.tint(d.ear * smooth(p.n @ p.face[:, 2], 0.3, 0.7), "#d0c4b0", 0.8)
    rings = smooth(np.abs(((d.tip * 5.5) % 1) - 0.5) * 2, 0.4, 0.6)
    p.tint(d.tail * rings, "#1c1614", 0.92)
    p.thin("Rabo", 1.9)
    p.long = 0.042 - 0.026 * d.face - 0.022 * d.shins - 0.028 * d.feet + 0.05 * d.tail + 0.016 * p.pull("Pescoco|Coluna")
    d.finish("#24160e", ("open", "shut"), size=0.92, nose="#1c1412", pupil=34)
    d.m.pose("b", head=(20, 0, 10))
    return d.m


@toy
def tiger_angry() -> Model:
    d = Cat("tiger-angry", "tiger", "tiger-stand", 46, coat("#b8661c", 0.014))
    p, q = d.p, d.q
    p.rgb = np.tile(np.array(Mat("#b8661e").rgb, dtype=F), (len(p.v), 1)) * (0.94 + 0.24 * d.grain)[:, None]
    p.tint(smooth(d.under, 0.05, 0.6) + 0.7 * smooth(np.abs(p.n[:, 0]) * -1 + 0.4, 0, 0.4) * d.shins, "#efe8da")
    cheeks = d.face * (1 - d.ear) * np.clip(smooth(-q[:, 1] - 0.55 + 0.4 * np.clip(np.abs(q[:, 0]) - 0.5, 0, 1), 0, 0.25) + smooth(-np.hypot(np.abs(q[:, 0]) - 0.55, q[:, 1] - 0.32), -0.36, -0.2), 0, 1)
    p.tint(cheeks, "#f1ebdf").tint(d.bands(11, thin=0.5, warp=0.26), "#15100d", 0.97)
    p.tint(d.ear * smooth(-(p.n @ p.face[:, 2]), -0.1, 0.3), "#17120f")
    ruff = d.face * (np.abs(q[:, 0]) > 0.95) * (q[:, 1] < 0.4) + p.pull("Pescoco3") * 0.4
    p.long = 0.015 - 0.007 * d.face + 0.05 * np.clip(ruff, 0, 1) + 0.014 * smooth(d.under, 0.2, 0.6)
    m = d.finish("#c89428", ("cross", "cross"), nose="#a45c50")
    m.pose("a", neck=(8, 0, 0), jaw=(4, 0, 0))
    m.pose("b", neck=(-6, 0, 0), head=(-8, 0, 0), jaw=(30, 0, 0), armR=(-24, 0, 0))
    return m


# --- birds ---------------------------------------------------------------------------------------

def _bird(name: str, found: str, yaw: float, down: Mat, *, scale: float = 1.0) -> tuple[Model, Pelt]:
    """Its feathers are the ones it had. They lie close, with a little down between them."""
    m = Model(name, yaw=yaw)
    frame = {"penguin": frames.PENGUIN, "flamingo": frames.FLAMINGO}.get(found, frames.OWL if found == "owl" else frames.BIRD)
    if found != "owl":  # Which only ever sits, or flies.
        m.traits["habit"] = found
    return m, pelt(m, found, frame.groups, down, scale=scale, pivots=frame.pivots)


@toy
def hen() -> Model:
    """After the chicken by pooiloui2."""
    m, p = _bird("hen", "hen", 44, plume("#a85c30", 0.012))
    p.grade((1.14, 1.04, 0.94), 1.06)
    red = (p.rgb[:, 0] > p.rgb[:, 1] * 1.75) & (p.pull("head|neck") > 0.6) & (p.v[:, 1] > 0.79)
    horny = p.pull("leg") * (p.v[:, 1] < 0.2) > 0.4
    beak_ = (p.v[:, 2] > 0.415) & (p.v[:, 1] > 0.8)
    p.long *= 1 - p.pull("head") * 0.6
    p.bare(red, Mat("#ffffff", rough=0.46, fuzz=0.1, stuff="skin")).bare(horny, Mat("#ffffff", rough=0.5, fuzz=0, stuff="scales")).bare(beak_, Mat("#ffffff", rough=0.36, fuzz=0))
    look(m, p, iris="#c8741c", pupil=26, ring=66, lid=hide("#b04038", 0.5), rim=hide("#7c2c28", 0.5), at=[(-0.052, 0.9, 0.366, 0.0155), (-0.128, 0.9, 0.366, 0.0155)], ways=[(1, 0.05, 0.25), (-1, 0.05, 0.25)], looks=("open", "wide"))
    m.pose("a", head=(2, 0, 0))
    m.pose("b", neck=(18, 0, 0), head=(24, 0, 0), wingL=(0, 0, 14), wingR=(0, 0, -14), tail1=(-10, 0, 0))
    return m


@toy
def penguin_sad() -> Model:
    """A black-footed penguin, scanned from a real one."""
    m, p = _bird("penguin-sad", "penguin", -14, plume("#1c1a20", 0.007))
    # Only the flippers go with the flippers, and not half its belly.
    for side, a, b in (("L", (0.15, 0.56, 0.07), (0.245, 0.29, 0.24)), ("R", (-0.14, 0.53, -0.01), (-0.24, 0.2, 0.01))):
        a_, b_ = vec(a), vec(b)
        t = np.clip((p.v - a_) @ (b_ - a_) / ((b_ - a_) @ (b_ - a_)), 0, 1)
        far = np.linalg.norm(p.v - a_ - t[:, None] * (b_ - a_), axis=1)
        i, trunk = p.names.index(f"wing{side}"), p.names.index("hips")
        lost = p.weight[:, i] * smooth(far, 0.045, 0.072)
        p.weight[:, i] -= lost
        p.weight[:, trunk] += lost
    p.grade((0.98, 0.96, 0.92), 1.12)
    beak_ = (p.v[:, 0] < -0.115) & (p.v[:, 1] > 0.8)
    p.bare(beak_, Mat("#ffffff", rough=0.34, fuzz=0)).bare(p.v[:, 1] < 0.045, Mat("#ffffff", rough=0.5, fuzz=0, stuff="scales"))
    look(m, p, iris="#4c2814", pupil=30, ring=70, lid=hide("#c89484", 0.5), rim=hide("#b88074", 0.5), at=[(-0.042, 0.927, 0.19, 0.0155), (-0.05, 0.927, 0.044, 0.0155)], ways=[(-0.12, 0.1, 1), (-0.3, 0.1, -1)], looks=("sad", "worry"))
    m.pose("a", neck=(10, 0, 0), head=(12, 0, 4))
    m.pose("b", neck=(4, 0, 0), head=(-6, 0, 0), wingL=(0, 0, 38), wingR=(0, 0, -38))
    m.traits["walks"] = 1
    return m


@toy
def owl() -> Model:
    """A great horned owl, scanned from a real one."""
    m, p = _bird("owl", "owl", 20, plume("#7c5c3c", 0.016))
    p.grade((1.36, 1.24, 1.08), 1.02)
    # The lamp of the museum left it rather purple. An owl is tawny and grey, with fine dark bars.
    light = p.rgb @ vec((0.35, 0.45, 0.2))
    warm = np.clip(1.4 * noise(p.v, 7, 4, 3) + 0.5, 0, 1)[:, None]
    tawny = (vec((1.18, 0.96, 0.68)) * warm + vec((1.06, 0.98, 0.86)) * (1 - warm)) * light[:, None]
    bars = smooth(np.sin(p.v[:, 1] * 95 + 5 * noise(p.v, 9, 2) + 3 * np.abs(p.v[:, 0]) * 10), 0.35, 0.95) * smooth(light, 0.25, 0.45)
    p.rgb = ((p.rgb * 0.2 + tawny * 0.8) * (1 - 0.34 * bars)[:, None]).astype(F)
    # Its head is turned a little to its right, and so are its eyes.
    a, b = p.eyes
    a, b = [p.v[np.argmin(np.linalg.norm((p.v - vec(e)) * vec((1, 1, 0.3)), axis=1))] for e in (a[:3], a[:3] + vec((-0.14, 0, -0.02)))]
    look(m, p, iris="#e0a020", pupil=30, ring=74, lid=hide("#5c4430", 0.6), at=[(*a, 0.043), (*b, 0.043)], ways=[(0.35, 0.0, 1), (-0.45, 0.0, 1)], looks=("open", "wide"), deep=0.35)
    m.pose("b", head=(0, 24, 8), wingL=(0, 0, 30), wingR=(0, 0, -30))
    m.traits["flies"] = 1
    return m


@toy
def crow() -> Model:
    """An American crow, scanned from a real one."""
    m, p = _bird("crow", "crow", 42, plume("#16161c", 0.01))
    # What was left of the branch it was sitting on, a little way below its feet.
    twig = (p.v[:, 1] < 0.11) & (p.v[:, 2] > 0.12)
    p.f = p.f[~twig[p.f].any(axis=1)]
    p.shift((0, -0.115, 0))
    for own, _ in p.groups:
        m.bones[own].at = m.bones[own].at + vec((0, -0.115, 0))
    p.grade((0.72, 0.72, 0.82), 1.1)
    leg_ = p.pull("leg") > 0.5
    p.bare(leg_, Mat("#ffffff", rough=0.45, fuzz=0, stuff="scales"))
    mine = p.v[p.pull("head") > 0.5]
    tip = mine[mine[:, 1].argmin()]
    p.bare((np.linalg.norm(p.v - tip, axis=1) < 0.24) & (p.pull("head") > 0.5), Mat("#ffffff", rough=0.3, fuzz=0))
    top = mine[mine[:, 1].argmax()]
    middle = tip + (top - tip) * 0.62 + vec((0, 0, -0.02))
    spots = [p.v[np.argmin(np.linalg.norm(p.v - (middle + vec((s * 0.2, 0.02, 0.0))), axis=1))] for s in (1, -1)]
    look(m, p, iris="#0c0a0a", white="#0c0a0a", pupil=60, ring=70, lid=hide("#1c1a1e", 0.6), at=[(*q, 0.027) for q in spots], ways=[(1, 0.1, 0.35), (-1, 0.1, 0.35)], looks=("open", "wide"), deep=0.2)
    # Its toes were lost in the scan: three forwards and one back, each with a claw.
    horn_ = Mat("#1c1a1e", rough=0.5, fuzz=0, stuff="scales")
    for t in "LR":
        at = p.at(f"leg{t}4") * vec((1, 0, 1)) + vec((0, 0.022, 0))
        for turn_, long in ((-28, 0.2), (0, 0.25), (28, 0.2), (180, 0.17)):
            way = vec((math.sin(math.radians(turn_)), 0, math.cos(math.radians(turn_))))
            m.solid(f"toe{t}", horn_, rod([at + vec((0, 0.02, 0)), at + way * long * 0.5 + vec((0, 0.006, 0)), at + way * long * 0.86, at + way * long + vec((0, -0.016, 0))], [0.02, 0.017, 0.013, 0.003], 7, 10))
    m.pose("a", neck=(-22, 0, 0), head=(-26, 0, 0))
    m.pose("b", neck=(-34, 0, 0), head=(-34, 0, 6), wingL=(0, 0, 34), wingR=(0, 0, -34))
    return m


@toy
def flamingo() -> Model:
    """After the flamingo by muppe5."""
    m, p = _bird("flamingo", "flamingo", 52, plume("#e88c84", 0.012))
    p.grade((0.94, 0.86, 0.84), 1.12)
    p.long *= 1 - p.pull("leg") - 0.5 * p.pull("head|neck")
    p.bare(p.pull("leg") > 0.55, Mat("#ffffff", rough=0.5, fuzz=0, stuff="scales")).bare((p.v[:, 2] > 0.235) & (p.v[:, 1] > 0.76) & (p.v[:, 1] < 0.915), Mat("#ffffff", rough=0.34, fuzz=0))
    look(m, p, iris="#e0c040", pupil=26, ring=70, lid=hide("#d87c74", 0.5), at=[(0.05, 0.935, 0.224, 0.0085), (-0.014, 0.935, 0.224, 0.0085)], ways=[(1, 0, 0.3), (-1, 0, 0.3)], looks=("open", "soft"))
    m.pose("b", neck=(14, 0, 0), head=(-10, 0, 0), wingL=(0, 0, 10), wingR=(0, 0, -10))
    return m


@toy
def rooster() -> Model:
    """The hen's body with a cockerel's colours: a golden cape, a dark green breast and a fountain of a tail."""
    m, p = _bird("rooster", "hen", 40, plume("#8a3014", 0.014))
    first = p.rgb.copy()
    light = (first @ vec((0.4, 0.4, 0.2)))[:, None] / 0.42
    red = (first[:, 0] > first[:, 1] * 1.75) & (p.pull("head|neck") > 0.6) & (p.v[:, 1] > 0.79)
    horny = p.pull("leg") * (p.v[:, 1] < 0.2) > 0.4
    beak_ = (p.v[:, 2] > 0.415) & (p.v[:, 1] > 0.8)
    plain_ = ~(red | horny | beak_)
    cape = smooth(p.pull("neck|head"), 0.25, 0.7)
    breast = smooth(-p.v[:, 1] + 0.55, -0.02, 0.12) * (1 - cape)
    p.tint(plain_ * 1.0, "#7c2c12", 0.86).tint(plain_ * breast, "#14201c", 0.94).tint(plain_ * cape, "#c8842c", 0.92).tint(plain_ * smooth(p.pull("wing") * (p.v[:, 2] < -0.04), 0.4, 0.7), "#17302a", 0.85).tint(plain_ * p.pull("tail"), "#122420", 0.95)
    p.rgb[plain_] = np.clip(p.rgb[plain_] * (0.45 + 0.6 * light[plain_]), 0, 1)
    p.long = np.where(plain_, 0.012 + 0.034 * cape * (1 - 0.6 * p.pull("head")), 0)
    # A bigger comb and longer wattles than hers.
    top = p.v[red & (p.v[:, 1] > 0.93)].mean(axis=0) - vec((0, 0.03, 0))
    p.shape(smooth(p.v[:, 1], 0.915, 0.94) * red, top, (1.2, 1.9, 1.25)).shape(red * smooth(-p.v[:, 1], -0.86, -0.83), (-0.09, 0.86, 0.38), (1.1, 1.6, 1.1))
    p.bare(red, Mat("#ffffff", rough=0.44, fuzz=0.1, stuff="skin")).bare(horny, Mat("#ffffff", rough=0.5, fuzz=0, stuff="scales")).bare(beak_, Mat("#ffffff", rough=0.36, fuzz=0))
    p.rgb[red] = first[red] * vec((1.05, 0.62, 0.6))
    look(m, p, iris="#c8641c", pupil=26, ring=66, lid=hide("#a03028", 0.5), rim=hide("#6c2420", 0.5), at=[(-0.052, 0.9, 0.366, 0.0155), (-0.128, 0.9, 0.366, 0.0155)], ways=[(1, 0.05, 0.25), (-1, 0.05, 0.25)], looks=("open", "wide"))
    g = np.random.default_rng(3)
    root = p.at("tail") + vec((0, 0.03, -0.06))
    shine = Mat("#123c30", rough=0.24, metal=0.35, fuzz=0, stuff="feather")
    for i in range(24):  # Sickle feathers arch up and over.
        q = (i - 11.5) / 11.5
        up, back = 0.34 - 0.1 * abs(q) + g.normal(0, 0.018), 0.3 + g.normal(0, 0.03)
        path = curve([root + vec((q * 0.03, 0, 0)), root + vec((q * 0.07, up * 0.75, -back * 0.25)), root + vec((q * 0.12, up * 0.88, -back * 0.8)), root + vec((q * 0.15, up * 0.28, -back * 1.25))], 11)
        way = unit(np.gradient(path, axis=0))
        side = unit(np.cross(way, vec((0, 1, 0.4))))
        wide = 0.024 * np.sin(np.linspace(0.14, 0.97, 12) ** 0.8 * np.pi) ** 0.6
        v = np.concatenate([path - side * wide[:, None], path + np.cross(side, way) * 0.003, path + side * wide[:, None]])
        n = np.tile(unit(np.cross(side, way)), (3, 1))
        f_ = np.array([(a * 12 + j, (a + 1) * 12 + j, a * 12 + j + 1) for a in range(2) for j in range(11)] + [(a * 12 + j + 1, (a + 1) * 12 + j, (a + 1) * 12 + j + 1) for a in range(2) for j in range(11)])
        m.solid("tail1", (shine, Mat("#1c2c40", rough=0.24, metal=0.35, fuzz=0, stuff="feather"), shine, quill("#7c3014"))[i % 4], Solid(v.astype(F), n.astype(F), f_))
    m.pose("a", neck=(-6, 0, 0))
    m.pose("b", neck=(-26, 0, 0), head=(-16, 0, 0), wingL=(0, 0, 44), wingR=(0, 0, -44))
    return m


# --- everybody else ------------------------------------------------------------------------------


@toy
def rabbit() -> Model:
    m, _ = _hare("rabbit", "hare-nap", ("open", "shut"), 36, back_="#84766a", dark="#443c36", side_="#9c8874", pale="#e4dccc", iris="#3c2414", tame=True)
    m.pose("b", ribs=dict(s=(1.03, 1.03, 1.0)), head=(5, 0, 5))
    return m


@toy
def bunny_scared() -> Model:
    m, _ = _hare("bunny-scared", "hare-sit", ("worry", "wide"), 12, back_="#d4ccc0", dark="#b4a898", side_="#dcd4c8", pale="#f0ebe2", iris="#5c3428", tame=True)
    m.pose("a", neck=(8, 0, 0), head=(8, 0, 0), earL=(-50, 0, -16), earR=(-46, 0, 16))
    m.pose("b", neck=(16, 0, 0), head=(14, 0, 0), earL=(-72, 0, -20), earR=(-68, 0, 20), armL=(-40, -10, 0), armR=(-40, 10, 0))
    return m


@toy
def mouse() -> Model:
    """The field mouse of the night wood."""
    m, _ = _grey_mouse("mouse", "mouse-beg", ("open", "shut"), 34)
    m.pose("b", head=(14, 0, 4), ribs=dict(s=(1.03, 0.98, 1.03)))
    return m


@toy
def horse() -> Model:
    """A bay mare, after the horse by Amitesh Nandan."""
    m = Model("horse", yaw=52)
    p = pelt(m, "horse", frames.HORSE.groups, coat("#7c4a28", 0.007), pivots=frames.HORSE.pivots)
    m.traits |= {"quad": 1, "habit": "horse"}
    light = np.clip((p.rgb @ vec((0.4, 0.4, 0.2))) / 0.55, 0.5, 1.25)[:, None]
    p.rgb = np.array(Mat("#80451f").rgb, dtype=F) * light * (0.96 + 0.16 * noise(p.v, 9, 3))[:, None]
    legs = p.pull("arm|leg|blade")
    p.tint(legs * smooth(-p.v[:, 1], -0.36, -0.22), "#17110e", 0.94)
    head_ = p.pull("head")
    p.tint(head_ * smooth(-(p.v[:, 1] - 0.79 + 0.4 * (0.56 - p.v[:, 2])), -0.02, 0.05), "#2c1c14", 0.8)
    x = p.v[:, 0] + 0.02
    p.tint(head_ * (np.abs(x) < 0.017) * (p.v[:, 2] > 0.5) * (p.n[:, 2] > 0.2), "#ece4d6")
    p.bare(p.v[:, 1] < 0.035, HOOF)
    p.rgb[p.v[:, 1] < 0.035] = np.array(HOOF.rgb)
    # Mane and tail.
    crest = p.pull("neck|head") * smooth(-np.abs(x), -0.036, -0.012) * smooth(p.n[:, 1] - 0.6 * p.n[:, 2], 0.25, 0.7) * (p.v[:, 2] < 0.52)
    p.long += 0.15 * crest
    p.lie = np.where(crest[:, None] > 0.05, vec((1.0, -0.9, -0.25)), p.lie)
    p.tint(crest, "#130e0c")
    brush = p.pull("tail") * smooth(-p.v[:, 2], 0.5, 0.56)
    p.long += 0.16 * brush
    p.lie = np.where(brush[:, None] > 0.2, vec((0, -1, -0.18)), p.lie)
    p.tint(brush, "#130e0c")
    p.face = turn((28, 0, 0)).astype(F)
    look(m, p, iris="#2c180e", white="#1c120c", pupil=44, ring=76, lid=hide("#5c3218", 0.6), at=[(0.037, 0.862, 0.523, 0.018), (-0.077, 0.862, 0.523, 0.018)], ways=[(1, 0.05, 0.5), (-1, 0.05, 0.5)], looks=("open", "wide"))
    m.pose("a", neck=(4, 0, 0))
    m.pose("b", neck=(-14, 0, 0), head=(-14, 0, 0), tail1=(-14, 10, 0))
    return m


# --- small things, and the sea -------------------------------------------------------------------


@toy
def butterfly() -> Model:
    """A monarch, scanned by the library of Virginia Tech from one in its collection."""
    m = Model("butterfly", yaw=0)
    p = pelt(m, "butterfly", [("body", ""), ("torso", "trunk"), ("head", "front"), ("wingL", "left"), ("wingR", "right")], Mat("#ffffff", rough=0.7, fuzz=0.35, stuff="leaf"), bones={"trunk": (0, 0.45, 0), "front": (0, 0.58, 0), "left": (0.03, 0.5, 0), "right": (-0.03, 0.5, 0)})
    slim = np.abs(p.v[:, 0]) < 0.045 + 0.03 * (np.abs(p.v[:, 1] - 0.5) < 0.12)
    p.belong("left", ~slim & (p.v[:, 0] > 0)).belong("right", ~slim & (p.v[:, 0] < 0)).belong("front", slim & (p.v[:, 1] > 0.575))
    p.grade((1.06, 0.9, 0.72), 1.3)
    p.long = np.where(slim, 0.012, 0)
    for s in (1, -1):
        m.solid("head", Mat("#1a1412", rough=0.5, fuzz=0), rod([(s * 0.012, 0.61, 0.0), (s * 0.05, 0.72, 0.03), (s * 0.1, 0.8, 0.045)], [0.0035, 0.003, 0.0065], 6, 9))
    m.pose("a", wingL=(0, 22, 0), wingR=(0, -22, 0))
    m.pose("b", wingL=(0, -34, 8), wingR=(0, 34, -8))
    m.traits["flutters"] = 9
    return m


@toy
def turtle() -> Model:
    """A hawksbill, scanned by the Auckland Museum from a real one."""
    m = Model("turtle", yaw=48)
    groups = [("body", ""), ("torso", "hips"), ("neck", "neck"), ("neck.head", "head"), ("armL", "armL"), ("armR", "armR"), ("legL", "legL"), ("legR", "legR")]
    p = pelt(m, "turtle", groups, Mat("#ffffff", rough=0.42, fuzz=0, stuff="leather"), scale=0.42)
    p.grade((2.1, 1.75, 1.25), 0.95)
    p.bare(p.pull("neck|head|arm|leg") > 0.5, Mat("#ffffff", rough=0.4, fuzz=0, stuff="scales"))
    # Flippers for swimming with: the real one had folded them away.
    skin_ = Mat("#6c5a3c", rough=0.4, fuzz=0, stuff="scales")
    for s, t in LR:
        flip = m.clay(k=0.02, detail=90, tris=1800, joint=0.02)
        a = vec((s * 0.3, 0.09, 0.36))
        flip.slab(f"arm{t}", tuple(a + vec((s * 0.24, -0.02, -0.1))), blob([(-0.26, 0.05), (-0.05, 0.11), (0.2, 0.03), (0.34, -0.1), (0.3, -0.15), (0.1, -0.07), (-0.1, -0.06), (-0.26, -0.06)]) * vec((s, 1, 1))[:2], 0.012, skin_, rot=(-84, 0, s * -8), puff=0.02)
        flip.weather(0.004, 26, 3, 3, True)
    mine = p.v[p.pull("head") > 0.5]
    nose = mine[mine[:, 2].argmax()]
    spots = [p.v[np.argmin(np.linalg.norm(p.v - (nose + vec((s * 0.055, 0.005, -0.075))), axis=1))] for s in (1, -1)]
    look(m, p, iris="#1c1410", white="#1c1410", pupil=50, ring=80, lid=hide("#4c4030", 0.5), at=[(*q, 0.017) for q in spots], ways=[(1, 0.15, 0.4), (-1, 0.15, 0.4)], looks=("open", "soft"))
    m.pose("b", neck=(-8, 0, 0), head=(-6, 0, 6), armL=(0, 0, 34), armR=(0, 0, -34), body=(-8, 0, 0))
    m.traits["quad"] = 1
    m.traits |= {"swims": 1, "strokes": "turtle"}
    return m


#: Its legs, from front to back: where hip, knee and tip are to the left and towards the nose, measured on the scan.
CRAB_LEGS = {
    "0L": ((0.46, -0.12), (0.83, 0.06), (0.79, 0.29)), "1L": ((0.36, -0.29), (0.93, -0.2), (0.69, -0.35)), "2L": ((0.3, -0.39), (0.83, -0.46), (0.53, -0.8)), "3L": ((0.22, -0.45), (0.62, -0.4), (0.43, -0.92)),
    "0R": ((-0.5, -0.12), (-0.98, 0.03), (-1.07, 0.19)), "1R": ((-0.4, -0.29), (-1.13, -0.24), (-1.04, -0.36)), "2R": ((-0.34, -0.38), (-0.88, -0.42), (-0.65, -0.86)), "3R": ((-0.26, -0.44), (-0.69, -0.57), (-0.26, -0.95)),
}


def _crab_legs() -> dict[str, tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]]:
    """The eight legs of the crab: which points are theirs, how far along each one is (1 at the knee, 2 at the tip), and where hip, knee and tip are."""
    with np.load(FOUND / "crab.npz") as box:
        v = box["v"].astype(float)
    out = ((v[:, 0] / 0.47) ** 2 + ((v[:, 2] + 0.12) / 0.33) ** 2 > 1) & (v[:, 2] < 0.34) & ~((v[:, 2] > 0.02) & (np.abs(v[:, 0]) < 0.72)) & ~((v[:, 1] > 0.62) & (v[:, 2] > 0.02))
    ends, far, along = {}, [], []
    for name, line in CRAB_LEGS.items():
        joints = []
        for k, (x, z) in enumerate(line):  # As high as the leg is there. A tip is as low as it goes.
            near = np.hypot(v[:, 0] - x, v[:, 2] - z) < 0.075
            joints.append(np.array([x, v[near][:, 1].min() if k == 2 else np.median(v[near][:, 1]), z]))
        ends[name] = joints
        hip, knee, tip = joints
        a, b = knee - hip, tip - knee
        s1, s2 = np.clip((v - hip) @ a / (a @ a), 0, 1), np.clip((v - knee) @ b / (b @ b), 0, 1)
        d1, d2 = np.linalg.norm(v - hip - s1[:, None] * a, axis=1), np.linalg.norm(v - knee - s2[:, None] * b, axis=1)
        far.append(np.minimum(d1, d2))
        along.append(np.where(d1 < d2, s1, 1 + s2))
    whose = np.argmin(far, axis=0)
    return {name: (np.flatnonzero(out & (whose == i) & (far[i] < (0.13 if name[0] == "0" else 0.18))), along[i][out & (whose == i) & (far[i] < (0.13 if name[0] == "0" else 0.18))], *ends[name]) for i, name in enumerate(CRAB_LEGS)}


@toy
def crab() -> Model:
    """After the scan of a real one shared by nebulousflynn. The eyes on stalks are new."""
    m = Model("crab", yaw=14)
    legs = _crab_legs()
    groups = [("body", ""), ("torso", "shell"), ("head", "face"), ("armL", "left"), ("armR", "right")]
    stiff = {"shell": (0, 0.42, 0), "face": (0, 0.46, 0.1), "left": (0.24, 0.44, 0.1), "right": (-0.24, 0.44, 0.1)}
    for name, (_, _, hip, knee, _) in legs.items():
        groups += [(f"walk{name}", f"upper{name}"), (f"walk{name}.shin{name}", f"lower{name}")]
        stiff |= {f"upper{name}": tuple(hip), f"lower{name}": tuple(knee)}
    p = pelt(m, "crab", groups, Mat("#ffffff", rough=0.34, fuzz=0, stuff="leather"), scale=0.62, bones=stiff)
    for name, (mine, along, _, _, tip) in legs.items():
        i, j = p.names.index(f"upper{name}"), p.names.index(f"lower{name}")
        low, root_ = smooth(along, 0.9, 1.1), smooth(-along, -0.12, 0.0)
        p.weight[mine] = 0
        p.weight[mine, 0], p.weight[mine, i], p.weight[mine, j] = root_, (1 - low) * (1 - root_), low
        m.traits.setdefault("scuttles", {})[name] = [round(float(q) * 0.62, 4) for q in tip]  # type: ignore[attr-defined]
    walks = np.zeros(len(p.v), dtype=int)
    for i, (mine, along, *_) in enumerate(legs.values()):
        walks[mine] = np.where(along > 0.3, i + 1, 0)
    claws_ = (p.v[:, 2] > 0.13) & (walks == 0)
    p.belong("left", claws_ & (p.v[:, 0] > 0.0)).belong("right", claws_ & (p.v[:, 0] <= 0.0))
    # In the scan the legs had grown together with whatever they touched.
    p.f = p.f[(walks[p.f] == walks[p.f][:, :1]).all(axis=1) | ((walks[p.f].min(axis=1) == 0) & (np.ptp(p.v[p.f], axis=1).max(axis=1) < 0.03) & ~claws_[p.f].any(axis=1))]
    p.grade((1.02, 0.62, 0.42), 1.25)
    p.tint(smooth(p.n[:, 1], 0.2, 0.9) * (np.abs(p.v[:, 0]) < 0.32) * ~claws_, "#8c2c18", 0.6)
    for s, t in LR:  # Eyes on stalks.
        stalk = m.bone(f"ear{t}", (s * 0.07, 0.46, 0.13), "body")
        m.solid(stalk, Mat("#a84c28", rough=0.4, fuzz=0, stuff="leather"), rod([(s * 0.07, 0.44, 0.12), (s * 0.085, 0.55, 0.15)], [0.017, 0.013], 9, 4))
        m.solid(stalk, Mat("#0c0a08", rough=0.05, fuzz=0), sphere((0.024, 0.028, 0.024), 18).moved((s * 0.087, 0.57, 0.155)))
        m.solid(stalk, GLINT, sphere(0.004, 6).moved((s * 0.087 - 0.007, 0.582, 0.175)))
    m.pose("b", armL=(-18, -14, 0), armR=(-26, 14, 0), body=dict(t=(0, 0.03, 0)))
    m.traits["blinks"] = []
    m.traits["quad"] = 1
    return m


@toy
def seahorse() -> Model:
    """Scanned by rigsters from a real one."""
    m = Model("seahorse", yaw=-62)
    p = pelt(m, "seahorse", [("body", ""), ("torso", "trunk"), ("head", "front"), ("tail1", "curl")], Mat("#ffffff", rough=0.5, fuzz=0, stuff="scales"), bones={"trunk": (0, 0.55, 0), "front": (0, 0.8, 0), "curl": (0, 0.42, 0)})
    p.belong("front", p.v[:, 1] > 0.8).belong("curl", p.v[:, 1] < 0.42)
    for k in range(len(p.v)):  # Soft joints.
        y = p.v[k, 1]
        if 0.74 < y < 0.86:
            t = (y - 0.74) / 0.12
            p.weight[k] = [1 - t, t, 0]
        elif 0.34 < y < 0.5:
            t = (0.5 - y) / 0.16
            p.weight[k] = [1 - t, 0, t]
    green = p.rgb[:, 1] > p.rgb[:, 0]
    p.tint(green * 1.0, "#b8843c")
    p.grade((1.12, 0.8, 0.44), 1.2)
    p.tint(smooth(noise(p.v, 16, 3), 0.05, 0.35), "#c05c1c", 0.5)
    m.traits |= {"swims": 1, "strokes": "seahorse"}
    m.pose("b", head=(0, 0, 10), tail1=(0, 0, -18))
    return m


# --- dinosaurs -----------------------------------------------------------------------------------

def _on_skin(p: Pelt, x: float, y: float, z: float, r: float) -> list[tuple[float, float, float, float]]:
    """A pair of eyes, put on the skin nearest to where they should be."""
    return [(*p.v[np.argmin(np.linalg.norm(p.v - vec((s * x, y, z)), axis=1))], r) for s in (1, -1)]


@toy
def trex() -> Model:
    """After the Tyrannosaurus by PAndras."""
    m = Model("trex", yaw=48)
    p = pelt(m, "trex", frames.REX.groups, Mat("#ffffff", rough=0.56, fuzz=0, stuff="scales"), pivots=frames.REX.pivots)
    m.traits |= {"quad": 1, "habit": "rex"}
    p.grade((1.5, 1.4, 1.2), 1.06)
    p.tint(smooth(p.n[:, 1], 0.1, 0.8) * smooth(noise(p.v * vec((1, 0.5, 1)), 6, 4), -0.02, 0.25) * (1 - p.pull("jaw")), "#3c3020", 0.62)
    bony = (p.rgb.min(axis=1) > 0.62) & (p.pull("head|jaw") > 0.5)
    pink = (p.rgb[:, 0] > p.rgb[:, 1] * 1.45) & (p.pull("head|jaw") > 0.5) & (p.v[:, 1] < 0.74)
    p.bare(bony, IVORY).bare(pink, Mat("#ffffff", rough=0.24, fuzz=0, stuff="leather"))
    look(m, p, iris="#d09a20", pupil=15, ring=66, lid=Mat("#4c3c28", rough=0.5, fuzz=0, stuff="scales"), rim=Mat("#2c2014", rough=0.5, fuzz=0), at=_on_skin(p, 0.08, 0.815, 1.12, 0.021), ways=[(1, 0.05, 0.55), (-1, 0.05, 0.55)], looks=("open", "cross"), deep=0.15)
    m.pose("a", jaw=(-20, 0, 0), neck=(4, 0, 0))
    m.pose("b", neck=(-12, 0, 0), head=(-10, 0, 0), jaw=(4, 0, 0), armL=(-16, 0, 14), armR=(-16, 0, -14), tail1=(0, 14, 0), tail2=(0, 12, 0))
    return m


@toy
def baby_rex() -> Model:
    """A chick of a tyrannosaur, in its first down: a large head, large eyes and a short tail."""
    m = Model("baby-rex", yaw=40)
    p = pelt(m, "trex", frames.REX.groups, coat("#8c7448", 0.05), pivots=frames.REX.pivots)
    m.traits |= {"quad": 1, "habit": "rex"}
    p.grade((1.5, 1.4, 1.2), 1.06)
    p.tint(smooth(p.n[:, 1], 0.1, 0.8) * smooth(noise(p.v * vec((1, 0.5, 1)), 6, 4), -0.02, 0.25) * (1 - p.pull("jaw")), "#3c3020", 0.62)
    bony = (p.rgb.min(axis=1) > 0.62) & (p.pull("head|jaw") > 0.5)
    pink = (p.rgb[:, 0] > p.rgb[:, 1] * 1.45) & (p.pull("head|jaw") > 0.5) & (p.v[:, 1] < 0.74)
    p.bare(bony, IVORY).bare(pink, Mat("#ffffff", rough=0.24, fuzz=0, stuff="leather"))
    p.f = p.f[~(bony & (p.v[:, 1] < 0.76))[p.f].all(axis=1)]  # It has hardly any teeth yet.
    tail_ = p.pull("tail")
    at = p.at("tail").copy()
    p.shape(tail_, tuple(at), (0.9, 0.9, 0.5))
    p.joints[:, 2] = np.where([re.search("tail", n) is not None for n in p.names], at[2] + (p.joints[:, 2] - at[2]) * 0.5, p.joints[:, 2])
    head_, neck_ = p.pull("head|jaw"), p.at("head").copy()
    size = vec((1.42, 1.36, 0.92))
    p.shape(head_, tuple(neck_), size)
    p.thin("leg[LR]", 0.9)
    seen = p.v / 1.0
    dark = smooth(np.sin(seen[:, 2] * 17 + 3 * noise(seen, 5, 3)), 0.25, 0.7) * smooth(p.n[:, 1], -0.1, 0.5)
    down_ = np.array(Mat("#b89c60").rgb) * (0.86 + 0.34 * noise(seen, 18, 3))[:, None]
    feet = p.pull("leg[LR][34]") > 0.4
    mouth = pink | bony
    p.rgb = np.where((feet | mouth)[:, None], p.rgb, down_ * 0.8 + p.rgb * 0.2).astype(F)
    p.tint(dark * ~(feet | mouth), "#4c3a20", 0.7)
    p.long = np.where(feet | mouth, 0, 0.055 * (1 - 0.62 * head_))
    p.bare(feet, Mat("#ffffff", rough=0.56, fuzz=0, stuff="scales"))
    eyes_ = [(*q[:3], 0.044) for q in _on_skin(p, *(neck_ + (vec((0.08, 0.815, 1.12)) - neck_) * size), 0.044)]
    look(m, p, iris="#c08c20", pupil=26, ring=68, lid=hide("#6c5838", 0.6), rim=hide("#2c2014", 0.5), at=eyes_, ways=[(1, 0.05, 0.42), (-1, 0.05, 0.42)], looks=("open", "shut"))
    m.pose("a", jaw=(-31, 0, 0), neck=(-4, 0, 0))
    fold = {f"leg{t}": (-34, 0, s * 8) for s, t in LR} | {f"knee{t}": (52, 0, 0) for t in "LR"}
    m.pose("b", body=dict(t=(0, -0.24, 0)), jaw=(-31, 0, 0), neck=(20, 0, 0), head=(16, 0, 12), tail1=(0, 34, 0), tail2=(0, 30, 0), **fold)
    return m


@toy
def stegosaurus() -> Model:
    """After the Stegosaurus by PAndras."""
    m = Model("stegosaurus", yaw=54)
    p = pelt(m, "stegosaurus", frames.PILLARS.groups, Mat("#ffffff", rough=0.6, fuzz=0, stuff="scales"), pivots=frames.PILLARS.pivots)
    m.traits |= {"quad": 1, "habit": "dinosaur"}
    plate = smooth(p.rgb[:, 0] - p.rgb[:, 1], 0.02, 0.09) * (p.v[:, 1] > 0.5)
    first = p.rgb.copy()
    light = np.clip((first @ vec((0.35, 0.4, 0.25))) / 0.2, 0.55, 1.5)[:, None]
    p.rgb = np.array(Mat("#6c6a44").rgb, dtype=F) * light * (0.94 + 0.3 * noise(p.v, 10, 3))[:, None]
    p.tint(smooth(-p.n[:, 1], -0.1, 0.7) * (1 - plate), "#a89c6c", 0.75).tint(smooth(noise(p.v * vec((1, 0.5, 1)), 7, 6), 0.05, 0.3) * smooth(p.n[:, 1], -0.2, 0.5) * (1 - plate), "#3c3c24", 0.6)
    p.tint(plate, "#a4552c", 0.95).tint(plate * smooth(noise(p.v, 12, 2), -0.05, 0.25), "#6c2c18", 0.6)
    p.bare(plate > 0.5, Mat("#ffffff", rough=0.5, fuzz=0, stuff="leather"))
    look(m, p, iris="#c08a2c", pupil=18, ring=66, lid=Mat("#4c4a30", rough=0.5, fuzz=0, stuff="scales"), rim=Mat("#24200f", rough=0.5, fuzz=0), at=_on_skin(p, 0.07, 0.44, 0.945, 0.0155), ways=[(1, 0.05, 0.4), (-1, 0.05, 0.4)], looks=("open", "soft"), deep=0.15)
    m.pose("b", neck=(-12, 0, 0), head=(-8, 0, 6), tail1=(0, 28, 0), tail2=(-8, 26, 0))
    return m


# --- more of the farm and the wood ---------------------------------------------------------------




def _bear(m: Model, looks: tuple[str, str], stance: str = "bear-sit", big: float = 0.0, seat: Sequence[float] = (0, 0, 0)) -> Pelt:
    """A brown bear, sitting. After the bear by Pebegou. If it is on something, `big` is how tall it would be standing up, and `seat` where its hips are."""
    skin = "bear-four" if stance == "bear-sit" else stance
    scale, shift = 1.0, vec((0, 0, 0))
    if big:
        bare_ = pelt(Model("rest"), skin, [("body", "")], Mat("#ffffff"))
        hips, loin = (bare_.joints[bare_.names.index(n), :3] for n in ("hips", "spine"))
        scale = big * 0.21 / float(np.linalg.norm(loin - hips))
        shift = vec(seat) - hips * scale
    p = pelt(m, skin, frames.BEAR.groups, coat("#5c3c24", 0.055), scale=scale * fitting(stance, skin), pivots=frames.BEAR.pivots)
    sits = Posture(p, stance, skin)
    first = p.rgb.copy()
    grain = noise(p.v / scale, 20, 3)
    p.rgb = np.array(Mat("#64401f").rgb, dtype=F) * (0.86 + 0.5 * grain)[:, None]
    p.tint(smooth(sits.v[:, 1] / scale, 0.35, 0.8) * smooth(grain, -0.05, 0.3), "#9c6c3c", 0.6).tint(p.pull("arm|leg") * 0.8, "#3c2616", 0.7)
    mine = p.v[p.pull("head") > 0.5]
    nose = mine[mine[:, 2].argmax()]
    near = np.linalg.norm(p.v - nose, axis=1) / scale
    muzzle = smooth(-near, -0.16, -0.07) * p.pull("head|jaw")
    p.tint(muzzle, "#a88458", 0.8)
    inside = p.calm((first[:, 0] > first[:, 1] * 1.5) & (p.pull("head|jaw") > 0.5) & (near < 0.17) & (p.v[:, 1] < nose[1] - 0.01 * scale), 1)
    teeth = (first.min(axis=1) > 0.5) & (p.pull("head|jaw") > 0.5)
    p.long = 0.055 - 0.034 * p.pull("head|jaw") - 0.03 * muzzle - 0.02 * p.pull("[234]$")
    p.rgb[inside] = first[inside]
    p.bare(inside, Mat("#ffffff", rough=0.3, fuzz=0, stuff="leather")).bare(teeth, IVORY)
    p.tint(near < 0.032, "#17110f").bare(near < 0.03, Mat("#ffffff", rough=0.3, fuzz=0, stuff="leather"))
    p.seat(0.5)
    p.shift(shift)
    for own in (name.split(".")[-1] for name, _ in frames.BEAR.groups):
        m.bones[own].at = m.bones[own].at + vec(shift)
    look(m, p, iris="#3c2010", pupil=36, ring=70, size=1.5, side=34, up=4, lid=hide("#3c2818", 0.6), looks=looks)
    hold(m, stance, skin)
    return p


@toy
def bear() -> Model:
    """Sitting down for the night."""
    m = Model("bear", yaw=22)
    _bear(m, ("half", "shut"))
    m.traits["habit"] = "bear"
    m.bright |= {"hips", "ribs"}
    m.pose("a", neck=(6, 0, 0), head=(6, 0, 3))
    m.pose("b", neck=(12, 0, 0), head=(14, 0, 8), jaw=(16, 0, 0), armR=(-24, 0, 0))
    return m


@toy
def bear_scooter() -> Model:
    """A bear on a yellow scooter, which is after the one by Pavlo Holubov."""
    k = 0.92
    m = Model("bear-scooter", yaw=58)
    m.bone("body", (0, 0, 0))  # It leans over about the line its tyres are on.
    ride = pelt(m, "scooter", [("scooter", ""), ("wheel0", "wheel0"), ("wheel1", "wheel1"), ("stand", "stand")], Mat("#ffffff", rough=0.3, fuzz=0, stuff="gloss"), scale=k, bones={"wheel0": (0, 0.175, 0.62), "wheel1": (0, 0.175, -0.43), "stand": (0, 0.2, 0.085), "deck": (0, 0.2, 0)})
    mirrors = (ride.v[:, 1] / k > 0.87) & (np.abs(ride.v[:, 0]) / k > 0.16)
    ride.f = ride.f[~mirrors[ride.f].any(axis=1)]
    ride.weight[:] = 0
    ride.weight[:, ride.names.index("deck")] = 1
    q = ride.v / k
    ride.belong("stand", (np.abs(q[:, 0]) > 0.125) & (q[:, 1] < 0.2) & (q[:, 2] > 0.0) & (q[:, 2] < 0.12))
    for i, z in enumerate((0.62, -0.43)):
        dark = ride.rgb.max(axis=1) < 0.3
        ride.belong(f"wheel{i}", (np.hypot(q[:, 1] - 0.175, q[:, 2] - z) < 0.19) & (np.abs(q[:, 0]) < 0.075) & (dark | (np.hypot(q[:, 1] - 0.175, q[:, 2] - z) < 0.11)))
    tyre = (ride.rgb.max(axis=1) < 0.26)
    grey = (np.ptp(ride.rgb, axis=1) < 0.1) & (ride.rgb.min(axis=1) > 0.3)
    ride.bare(tyre, RUBBER).bare(grey, Mat("#ffffff", rough=0.22, metal=0.8, fuzz=0, stuff="gloss"))
    _bear(m, ("open", "open"), "bear-ride", 1.6, (0, 0.803, -0.12))
    m.pose("b", head=(-8, 0, 0), jaw=(14, 0, 0))
    m.traits["axles"], m.traits["wheel"], m.traits["drives"], m.traits["quad"] = round(1.05 * k, 3), round(0.175 * k, 3), 1, 1
    m.traits["bike"] = 1
    return m


@toy
def bunny_traveller() -> Model:
    """A rabbit that is ready to go, beside an old suitcase after the one by MrZeuglodon."""
    m, p = _hare("bunny-traveller", "hare-sit", ("open", "wide"), 30, back_="#84766a", dark="#443c36", side_="#9c8874", pale="#e4dccc", iris="#3c2414", tame=True)
    case = pelt(m, "suitcase", [("case", "")], Mat("#ffffff", rough=0.5, fuzz=0, stuff="leather"), scale=0.22, bones={"deck": (0, 0.2, 0)})
    case.grade((1.5, 1.05, 0.8), 0.86)
    shine = (np.ptp(case.rgb, axis=1) < 0.08) & (case.rgb.min(axis=1) > 0.4)
    case.bare(shine, STEEL)
    turned = turn((0, 38, 0))
    case.v, case.n = (case.v @ turned.T + vec((0.46, 0, 0.0))).astype(F), (case.n @ turned.T).astype(F)
    m.pose("b", head=(-10, 0, 6))
    return m


# --- machines ------------------------------------------------------------------------------------


def _machine(name: str, found: str, yaw: float, bones: dict[str, tuple[float, float, float]], groups: list[tuple[str, str]], paint: Mat, *, scale: float = 1.0) -> tuple[Model, Pelt]:
    """Something with an engine, in stiff pieces."""
    m = Model(name, yaw=yaw)
    p = pelt(m, found, [("body", ""), ("torso", "shell"), *groups], paint, scale=scale, bones={"shell": (0, 0.4 * scale, 0)} | {k: tuple(c * scale for c in at) for k, at in bones.items()})
    m.traits["quad"] = 1
    return m, p


def _wheels(m: Model, p: Pelt, axles: Sequence[float], high: float, r: float, inside: float, *, drives: bool = True, scale: float = 1.0) -> None:
    """Hangs its wheels on axles of their own, so that they roll and steer."""
    for i, z in enumerate(axles):
        round_ = np.hypot(p.v[:, 1] - high * scale, p.v[:, 2] - z * scale) < r * 1.04 * scale
        for s, t in LR:
            p.belong(f"wheel{i}{t}", round_ & (s * p.v[:, 0] > inside * scale))
    m.traits["axles"], m.traits["wheel"] = round((axles[0] - axles[1]) * scale, 3), round(r * scale, 3)
    if drives:
        m.traits["drives"] = 1


@toy
def digger() -> Model:
    """A crawler excavator, after the scan of a real one by thesidekick."""
    bones = {"tracks": (0, 0.2, -0.75), "boom": (0, 0.56, -0.42), "stick": (0, 0.92, 0.56), "scoop": (0, 0.32, 0.96)}
    m, p = _machine("digger", "digger", 58, bones, [("arm1", "boom"), ("arm1.arm2", "stick"), ("arm2.arm3", "scoop")], Mat("#ffffff", rough=0.5, fuzz=0, stuff="plain"))
    x, y, z = p.v.T
    arm = (np.abs(x) < 0.19) & (z > -0.4) & (y > 0.3) & ~((x > 0.06) & (z < -0.3))
    low = z > 0.5
    p.belong("boom", arm & ~low).belong("stick", low).belong("scoop", (z > 0.88) & (y < 0.36))
    p.belong("tracks", (y < 0.33) & (z < 0.3))
    p.grade((1.2, 1.12, 1.02), 1.0)
    orange = (p.rgb[:, 0] > p.rgb[:, 2] * 1.7) & (p.rgb[:, 0] > 0.3)
    dark_words = arm & ~low & ~orange & (y > 0.76) & (y < 0.9) & (np.abs(x) > 0.045)  # Its maker's name.
    p.tint(dark_words * 1.0, "#c8821c", 0.9)
    glass_ = (x > 0.06) & (z > -0.86) & (z < -0.3) & (y > 0.44) & (y < 0.75) & ~orange
    p.bare(orange, Mat("#ffffff", rough=0.36, fuzz=0, stuff="gloss")).bare(glass_, Mat("#ffffff", rough=0.12, fuzz=0, stuff="gloss"))
    p.tint(glass_ * 1.0, "#1c2628", 0.6)
    # It was standing on blocks. Now it stands on the ground, with its bucket held up.
    p.shift((0, -0.112, 0.35))
    for b in ("arm1", "arm2", "arm3", "torso"):
        m.bones[b].at = m.bones[b].at + vec((0, -0.112, 0.35))
    earth = m.bone("earth", tuple(m.bones["arm3"].at + vec((0, -0.12, 0.1))), "arm3")
    clod = m.clay(k=0.03, detail=60, tris=700)
    at = m.bones["arm3"].at
    clod.ball(earth, tuple(at + vec((0, -0.06, 0.13))), (0.12, 0.06, 0.09), MUD).weather(0.02, 14, 3)
    m.only("b", earth)
    m.pose("a", arm1=(-7, 0, 0))
    m.pose("b", arm1=(-22, 0, 0), arm2=(-24, 0, 0), arm3=(-34, 0, 0), body=(0, 5, 0))
    return m


@toy
def dumptruck() -> Model:
    """A site dumper, after the scan of a real one by leoskateman."""
    bones = {"tub": (0, 0.43, 0.62)} | {f"wheel{i}{t}": (s * 0.34, 0.18, z) for i, z in enumerate((0.58, -0.37)) for s, t in LR}
    m, p = _machine("dumptruck", "dumptruck", 52, bones, [("bed", "tub"), *((f"wheel{i}{t}", f"wheel{i}{t}") for i in (0, 1) for t in "LR")], Mat("#ffffff", rough=0.5, fuzz=0, stuff="plain"))
    x, y, z = p.v.T
    p.belong("tub", (z > -0.08) & (y > 0.42) & ~((z < 0.12) & (y < 0.5)))
    _wheels(m, p, (0.58, -0.37), 0.18, 0.2, 0.25)
    p.grade((1.16, 1.1, 1.0), 1.0)
    yellow = (p.rgb[:, 0] > p.rgb[:, 2] * 1.7) & (p.rgb[:, 0] > 0.3)
    p.bare(yellow, Mat("#ffffff", rough=0.38, fuzz=0, stuff="gloss"))
    load, fall = m.bone("load", (0, 0.7, 0.45), "bed"), m.bone("fall", (0, 0.1, 1.15))
    heap = m.clay(k=0.04, detail=70, tris=1200)
    heap.ball(load, (0, 0.68, 0.42), (0.3, 0.14, 0.36), MUD).weather(0.03, 12, 4)
    pile = m.clay(k=0.04, detail=70, tris=1200)
    pile.ball(fall, (0, 0.02, 1.2), (0.36, 0.17, 0.26), MUD).weather(0.03, 12, 5)
    m.only("a", load).only("b", fall)
    m.pose("b", bed=(48, 0, 0), body=(2, 0, 0))
    return m


@toy
def police_car() -> Model:
    """After the police car by Daniel Zhabotinsky."""
    k = 0.62
    bones = {f"wheel{i}{t}": (s * 0.45, 0.19, z) for i, z in enumerate((0.92, -0.86)) for s, t in LR}
    m, p = _machine("police-car", "police-car", 62, bones, [(f"wheel{i}{t}", f"wheel{i}{t}") for i in (0, 1) for t in "LR"], gloss("#ffffff", 0.2), scale=k)
    x, y, z = (p.v / k).T
    front, rear = (float(np.median(z[p.made("RIM") & (z * s > 0)])) for s in (1, -1))
    for i, q in enumerate((front, rear)):
        for t in "LR":
            m.bones[f"wheel{i}{t}"].at = m.bones[f"wheel{i}{t}"].at * vec((1, 1, 0)) + vec((0, 0, q * k))
    glass_, trim_, rim, lamps_, seats = p.made("GLASS"), p.made("BOTTOM"), p.made("RIM"), p.made("lights"), p.made("INTERIOR")
    # The lettering was too fine to keep: the doors are plain white, and there is a blue stripe along them.
    shell = p.made("Bodycolor")
    white = shell & (p.rgb.min(axis=1) > 0.3) & (np.abs(x) > 0.36)
    p.tint(white * 1.0, "#e8e8e6")
    p.tint(white * (np.abs(y - 0.43) < 0.03), "#1c3c84")
    black = shell & (p.rgb.max(axis=1) < 0.55) & ~white
    p.tint(black * 1.0, "#101114", 0.94)
    p.tint(glass_ * 1.0, "#10181a")
    tyre = rim & (p.rgb.max(axis=1) < 0.34)
    p.bare(trim_, Mat("#ffffff", rough=0.34, metal=0.3, fuzz=0, stuff="gloss")).bare(rim & ~tyre, Mat("#ffffff", rough=0.24, metal=0.85, fuzz=0, stuff="gloss")).bare(tyre, RUBBER)
    p.bare(glass_, PANE).bare(seats, Mat("#ffffff", rough=0.8, fuzz=0, stuff="cloth")).bare(lamps_, Mat("#ffffff", rough=0.12, fuzz=0, stuff="gloss"))
    beacon = lamps_ & (y > 0.86)
    p.tint(beacon * (x > 0.0), "#c0140c").tint(beacon * (x <= 0.0), "#1440c8")
    p.bare(beacon, Mat("#ffffff", rough=0.12, glow=0.55, fuzz=0, stuff="gloss"))
    _wheels(m, p, (front, rear), 0.19, 0.2, 0.33, scale=k)
    m.pose("b", body=dict(t=(0, 0.012, 0), r=(-2, 0, 0)))
    m.traits["flashes"] = 1
    return m


@toy
def balloon() -> Model:
    """A hot air balloon, after the one by volbergd."""
    m = Model("balloon", yaw=0)
    p = pelt(m, "balloon", [("body", ""), ("torso", "bag"), ("head", "basket")], Mat("#ffffff", rough=0.62, fuzz=0.1, stuff="cloth"), bones={"bag": (0, 0.62, 0), "basket": (0, 0.08, 0)})
    basket_ = p.v[:, 1] < 0.17
    p.belong("basket", basket_)
    p.bare(basket_, Mat("#ffffff", rough=0.85, fuzz=0, stuff="thatch"))
    p.grade((0.96, 0.92, 0.88), 1.2)
    fire_ = m.bone("fire", (0, 0.17, 0), "body")
    m.solid(fire_, Mat("#ffb040", rough=0.9, glow=1.0, fuzz=0), lathe([(0.0, 0.155), (0.013, 0.17), (0.017, 0.195), (0.009, 0.225), (0.0, 0.25)], 14, 60))
    m.only("b", fire_)
    m.pose("b", torso=dict(s=(1.03, 1.03, 1.03)))
    m.traits["floats"] = 1
    m.traits["craft"] = "bag"
    return m


@toy
def sailboat() -> Model:
    """A gaff cutter under sail, after the boat by Yevhenii Dubiaha."""
    m = Model("sailboat", yaw=66)
    p = pelt(m, "sailboat", [("body", ""), ("torso", "hull")], Mat("#ffffff", rough=0.6, fuzz=0, stuff="wood"), bones={"hull": (0, 0.2, 0)})
    sails = (p.rgb[:, 0] > 0.6) & (p.rgb[:, 2] < p.rgb[:, 0] * 0.8) & (p.v[:, 1] > 0.24)
    p.tint(sails * 1.0, "#e4d8bc", 0.8).bare(sails, Mat("#ffffff", rough=0.85, fuzz=0.2, stuff="cloth"))
    p.grade((1.05, 1.0, 0.95), 1.05)
    m.pose("a", body=(0, 0, 3))
    m.pose("b", body=(0, 0, -5))
    m.traits["bobs"] = 1
    m.traits["craft"] = "hull"
    return m


AXLES = {2.294: 0.11, 1.826: 0.11, 1.396: 0.235, 0.859: 0.235, 0.331: 0.235, -0.374: 0.12, -1.167: 0.125, -1.592: 0.125, -1.993: 0.125, -2.43: 0.125}


@toy
def train() -> Model:
    """An A4, the fastest steam engine there ever was, in its first blue paint. After the one by timblewee."""
    from wheels import STEAM, _puffs

    k = 0.98
    wheels_ = {f"wheel{i + 2}": (0.0, r + 0.02, z) for i, (z, r) in enumerate(AXLES.items())}
    m, p = _machine("train", "train", 62, wheels_, [(n, n) for n in wheels_], Mat("#ffffff", rough=0.4, fuzz=0, stuff="gloss"), scale=k)
    x, y, z = (p.v / k).T
    round_ = p.made("Button_Silver|Black_Paint.001|Roof_Black")
    for n, (_, up, at) in wheels_.items():
        r = up - 0.02
        near = round_ & (np.hypot(y - up, z - at) < r * 1.15)
        for i in np.unique(p.part[near]):  # Only what is a wheel and nothing else goes round.
            mine = p.part == i
            if np.ptp(z[mine]) < r * 2.4 and np.ptp(y[mine]) < r * 2.4 and abs(np.median(z[mine]) - at) < 0.1:
                p.belong(n, mine)
    body = p.made("^Body")
    light = p.rgb.max(axis=1)
    p.tint(body * 1.0, "#1c4478")
    turning = p.pull("wheel") > 0.5
    p.tint(turning * (light < 0.5), "#7c2018").tint(p.made("^Wheels$") * 1.0, "#2c2420")
    bright = p.made("Silver")
    p.tint(bright * 1.0, "#b8bcc0").bare(bright, Mat("#ffffff", rough=0.22, metal=0.85, fuzz=0, stuff="gloss"))
    p.bare(p.made("Gold|Copper"), Mat("#ffffff", rough=0.25, metal=0.8, fuzz=0, stuff="gloss")).bare(body, Mat("#ffffff", rough=0.18, fuzz=0, stuff="gloss"))
    p.tint(p.made("Orange") * 1.0, "#b83018")
    coal_ = m.clay(k=0.04, detail=90, tris=1800)
    coal_.ball("torso", (0, 0.76 * k, -1.6 * k), (0.24 * k, 0.16 * k, 0.62 * k), Mat("#141416", rough=0.5, fuzz=0, stuff="rock"))
    coal_.weather(0.035, 16, 4)
    steam = m.bone("smoke", (0, 0.99 * k, 2.02 * k), "body")
    _puffs(m, steam, ((0, 1.02, 1.98, 0.07), (0.02, 1.13, 1.84, 0.11), (-0.03, 1.24, 1.6, 0.15), (0.03, 1.32, 1.26, 0.19), (0.0, 1.38, 0.8, 0.22), (0.03, 1.42, 0.28, 0.22), (-0.02, 1.44, -0.25, 0.18)), STEAM, 5200)
    m.pose("a", smoke=dict(s=0.8))
    m.pose("b", smoke=dict(s=1.1))
    return m


@toy
def plane() -> Model:
    """After the light aircraft by osmosikum."""
    from wheels import STEAM, _puffs

    k = 0.9
    m, p = _machine("plane", "plane", 40, {"prop": (0.0, 0.6, 1.76)}, [("spinprop", "prop")], Mat("#ffffff", rough=0.22, fuzz=0, stuff="gloss"), scale=k)
    x, y, z = (p.v / k).T
    p.belong("prop", z > 1.71)
    light = p.rgb @ vec((0.35, 0.4, 0.25))
    blue = p.rgb[:, 2] > p.rgb[:, 0] * 1.6
    pane = p.made("window")
    p.tint(blue * 1.0, "#1c3c8c", 0.8).tint((~blue & ~pane & (light > 0.3)) * 1.0, "#e4e6e8", 0.85)
    p.tint(pane * 1.0, "#1c282c", 0.9).bare(pane, PANE)
    tyre = (y < 0.24) & (light < 0.2)
    p.bare(tyre, RUBBER)
    m.traits["spinprop"], m.traits["hovers"] = "z", 1
    puff = m.bone("smoke", (0, 0.55 * k, -1.8 * k), "body")
    _puffs(m, puff, ((0, 0.5, -1.85, 0.07), (0.03, 0.5, -2.05, 0.1), (-0.03, 0.48, -2.3, 0.12)), STEAM, 1600)
    m.only("b", puff)
    m.pose("b", body=(-14, 0, 12))
    m.traits["craft"] = "wing"
    return m


@toy
def helicopter() -> Model:
    """A Lynx, after the scan by artfletch. That one was painted for hiding; this one is painted to be seen, and comes to the rescue."""
    k = 0.95
    m, p = _machine("helicopter", "helicopter", 52, {"blades": (0.0, 0.86, 0.44), "back": (0.02, 0.72, -1.5)}, [("spinblades", "blades"), ("spinback", "back")], Mat("#ffffff", rough=0.34, fuzz=0, stuff="gloss"), scale=k)
    x, y, z = (p.v / k).T
    out = np.hypot(x, z - 0.44)
    top = (y > 0.835) & (z > -1.3) | (out < 0.08) & (y > 0.8) | (out > 0.45) & (y > 0.77) & (z > -1.1)
    tail_ = (np.hypot(y - 0.72, z + 1.5) < 0.3) & (x > 0.035) & (z < -1.2)
    p.belong("blades", top).belong("back", tail_)
    light = (p.rgb @ vec((0.35, 0.4, 0.25)))
    shell_ = ~top & ~tail_ & (light > 0.1) & (y > 0.2)
    shade = np.clip(light / 0.3, 0.55, 1.25)[:, None]
    white = smooth(y, 0.46, 0.475) * (1 - smooth(y, 0.53, 0.545))
    red, pale = np.array(Mat("#b81c14").rgb), np.array(Mat("#e8e8e6").rgb)
    paint_ = red * (1 - white[:, None]) + pale * white[:, None]
    p.rgb = np.where(shell_[:, None], paint_ * shade, p.rgb).astype(F)
    grey = (np.ptp(p.rgb, axis=1) < 0.05) & ~shell_
    p.bare(p.calm(grey & (y > 0.4) & (z > 0.3) & ~top, 1), PANE).bare((y < 0.2) & (light < 0.2), RUBBER)
    p.tint((top | tail_) * 1.0, "#3c4044", 0.7)
    m.traits["spinblades"], m.traits["spinback"], m.traits["hovers"] = "y", "x", 1
    m.pose("b", body=(10, 0, 6))
    m.traits["craft"] = "rotor"
    return m
