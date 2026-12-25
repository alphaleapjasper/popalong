"""Real people, from Microsoft's Rocketbox. `studio/tame.py` brings them in standing with their arms out; here they are posed by saying
where their hands and feet go. Measures are in shares of their own height."""
from __future__ import annotations

import math
import re
from typing import Sequence

from anatomy import angles
from clay import noise
from kinds import *  # noqa: F403
from pelt import FOUND, Pelt, look, pelt, smooth
from workshop import toy

LR = ((1, "L"), (-1, "R"))
FACE = "Neck|Head|Jaw|Eye|Mouth|Lip|lip|Cheek|Nose|Masseter|Caninus|Tongue"
BONES = [
    ("body", "Pelvis"), ("torso", "Spine|Clavicle"), ("torso.head", "Head|REye|LEye|UpperLip|Upperlip|Cheek|Nose|Caninus|Eyebrow|MouthCorner|Neck"), ("head.jaw", "Jaw|Bottom|Tongue|Masseter"),
    ("torso.armL", " L UpperArm"), ("armL.elbowL", " L Forearm"), ("elbowL.handL", " L (Hand|Finger)"), ("torso.armR", " R UpperArm"), ("armR.elbowR", " R Forearm"), ("elbowR.handR", " R (Hand|Finger)"),
    ("legL", " L Thigh"), ("legL.kneeL", " L Calf"), ("kneeL.footL", " L Foot"), ("footL.toeL", " L Toe"), ("legR", " R Thigh"), ("legR.kneeR", " R Calf"), ("kneeR.footR", " R Foot"), ("footR.toeR", " R Toe"),
]
PIVOTS = {"head": "Neck", "jaw": "MJaw", "torso": "Spine$", "handL": " L Hand$", "handR": " R Hand$", "footL": " L Foot$", "footR": " R Foot$"}
#: The bones whose turns were recorded, where that is not the first of a group.
HEART = {"torso": "Spine2$", "head": "Head$"}
#: The parts of a limb: the two bones that bend, and the one at the end.
LIMBS = {"arm": ("UpperArm$", "Forearm$", "Hand$", "arm", "elbow", "hand"), "leg": ("Thigh$", "Calf$", "Foot$", "leg", "knee", "foot")}

CLOTH = Mat("#ffffff", rough=0.86, fuzz=0.3, stuff="cloth")
SKIN = Mat("#ffffff", rough=0.5, fuzz=0.14, stuff="face")
TRESS = Mat("#ffffff", rough=0.5, fuzz=0.1, stuff="tress")
SHOE = Mat("#ffffff", rough=0.5, fuzz=0, stuff="leather")


def frame(first: np.ndarray, second: np.ndarray) -> np.ndarray:
    """Axes that begin with one direction, and keep as near as they can to another."""
    a = unit(first)
    b = unit(second - a * (a @ second))
    return np.stack([a, b, np.cross(a, b)], axis=1)


def _spin(r: np.ndarray) -> list[float]:
    """A turn as the four numbers that the app keeps it in."""
    w = math.sqrt(max(0.0, 1 + float(np.trace(r)))) / 2
    if w > 1e-4:
        return [float(r[2, 1] - r[1, 2]) / (4 * w), float(r[0, 2] - r[2, 0]) / (4 * w), float(r[1, 0] - r[0, 1]) / (4 * w), w]
    values, vectors = np.linalg.eigh((r + r.T) / 2)
    return [*(float(q) for q in vectors[:, values.argmax()]), 0.0]


def _stuff(p: Pelt, scale: float) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Gives skin, hair, cloth and shoes their own surface. Returns what is head, what is hand and what is the colour of skin."""
    rough = p.v[:, 1] / scale
    head = p.pull(FACE) > 0.5
    hands = p.pull("Hand|Finger") > 0.5
    r, g, b = p.rgb.T
    eyes = p.eyes[:, 1:3].mean(axis=0) / scale
    # Hair is what is not the colour of skin, above the brows or behind the face. Brows and lips are painted on.
    flesh = p.calm((r > g * 1.12) & (g > b * 1.02) & (p.rgb.max(axis=1) > 0.22))
    flesh |= head & (rough < eyes[0] + 0.022) & (p.v[:, 2] / scale > eyes[1] - 0.022)
    p.bare(hands, SKIN).bare(head & flesh, SKIN).bare(head & ~flesh, TRESS).bare((p.pull("Foot|Toe") > 0.5) & (rough < 0.07), SHOE)
    return head, hands, flesh


class Folk:
    """Somebody, on their way to becoming a character."""

    def __init__(self, name: str, found: str, yaw: float = 12, *, scale: float = 1.0, iris: str = "#4c3826", looks: tuple[str, str] = ("open", "open")) -> None:
        self.m = Model(name, yaw=yaw)
        self.p: Pelt = pelt(self.m, found, BONES, CLOTH, scale=scale, pivots=PIVOTS)
        self.iris, self.looks, self.k = iris, looks, scale
        p = self.p
        # A shoulder moves with the arm as well as with the chest.
        for side in "LR":
            self._lend(f" {side} Clavicle", f" {side} UpperArm", 0.4)
        self.head, self.hands, self.flesh = _stuff(p, scale)
        self.settle(None, {"EyeBlinkTop": (0, -0.0032, 0.0008), "EyeBlinkBottom": (0, 0.0007, 0.0004)})

    def _lend(self, one: str, other: str, share: float) -> None:
        p = self.p
        i, j = (next(k for k, n in enumerate(p.names) if re.search(q, n)) for q in (one, other))
        near = smooth(p.v[:, 0] * (1 if " L" in one else -1), 0.05 * self.k, 0.11 * self.k)
        much = p.weight[:, i] * share * near
        p.weight[:, i] -= much
        p.weight[:, j] += much

    # --- where things are ------------------------------------------------------------------------

    def bone(self, side: str, name: str) -> np.ndarray:
        return self.p.at(f" {side} {name}").astype(float)

    def palm(self, side: str) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """The middle of a hand, the way its fingers point and the way its palm faces."""
        s = 1 if side == "L" else -1
        wrist, first, last = (self.bone(side, n) for n in ("Hand$", "Finger1$", "Finger4$"))
        knuckles = (first + last) / 2
        out = unit(np.cross(first - wrist, last - wrist)) * -s
        return wrist + (knuckles - wrist) * 0.92 + out * 0.012 * self.k, unit(knuckles - wrist), out

    # --- posing ----------------------------------------------------------------------------------

    def settle(self, turns: dict[str, Sequence[float]] | None = None, shifts: dict[str, Sequence[float]] | None = None) -> "Folk":
        """Turns their own bones, in degrees about left, up and forwards."""
        self.p.settle({k: turn(v) for k, v in (turns or {}).items()}, {k: vec(v) * self.k for k, v in (shifts or {}).items()})
        return self

    def grip(self, side: str, much: float = 0.3, thumb: float | None = None) -> "Folk":
        """Closes a hand: 0 is flat, 0.3 hangs loosely, 1 is a fist."""
        _, _, out = self.palm(side)
        turns = {}
        for f in range(5):
            for joint, name in enumerate((f"Finger{f}$", f"Finger{f}1$", f"Finger{f}2$")):
                full = ((26, 30, 40) if f == 0 else (62, 82, 58))[joint]
                share = (thumb if thumb is not None else much) if f == 0 else much * (1 + 0.08 * (f - 2))
                axis = np.cross(self.p.joints[next(i for i, n in enumerate(self.p.names) if re.search(f" {side} {name}", n)), 3:], out)
                turns[f" {side} {name}"] = about(tuple(axis), full * share)
        # Every joint turns in the frame of the one before it, which starts out as it is here.
        self.p.settle(turns)
        return self

    def _solve(self, limb: str, side: str, to: np.ndarray, pole: np.ndarray, end: np.ndarray | None) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """How the two long bones and the end of a limb turn, so that its end is at a place. Every answer is as seen from the bone before."""
        a, b, c = (self.bone(side, n) for n in LIMBS[limb][:3])
        upper, lower = np.linalg.norm(b - a), np.linalg.norm(c - b)
        far = float(np.clip(np.linalg.norm(to - a), abs(upper - lower) * 1.02, (upper + lower) * 0.998))
        way = unit(to - a)
        along = (upper**2 - lower**2 + far**2) / (2 * far)
        side_ = unit(pole - way * (way @ pole))
        joint = a + way * along + side_ * math.sqrt(max(0, upper**2 - along**2))
        tip = a + way * far
        # Which way the joint folds, now and then. An arm folds forwards and a leg backwards.
        fold = vec((0, 0, 1 if limb == "arm" else -1))
        before, after = np.cross(unit(b - a), fold), np.cross(joint - a, tip - joint)
        r1 = frame(joint - a, after) @ frame(b - a, before).T
        r2 = frame(tip - joint, after) @ frame(c - b, before).T
        if end is not None:  # The lower arm takes its share of a turn of the wrist.
            rest = end @ r2.T
            axis = unit(tip - joint)
            spin = math.degrees(2 * math.atan2(float(axis @ vec((rest[2, 1] - rest[1, 2], rest[0, 2] - rest[2, 0], rest[1, 0] - rest[0, 1]))) / 2, 1 + float(np.trace(rest)) / 1))
            r2 = about(tuple(axis), max(-70, min(70, spin * 0.55))) @ r2
        return r1, r1.T @ r2, r2.T @ (end if end is not None else r2)

    def reach(self, side: str, to: Sequence[float], *, elbow: Sequence[float] | None = None, fingers: Sequence[float] | None = None, facing_: Sequence[float] | None = None, tilt: Sequence[float] | None = None, pose: str | None = None) -> "Folk":
        """
        Puts the middle of a palm at a place, with the elbow towards `elbow`, the fingers pointing along `fingers` and the palm
        facing `facing_`, or the whole hand turned by `tilt` from how it is. They stand like that, unless it is for one of the
        model's two poses. Afterwards `carried` says where something in that hand ends up.
        """
        s = 1 if side == "L" else -1
        pole = vec(elbow if elbow is not None else (s * 0.5, -0.4, -0.8)).astype(float)
        middle, along, out = self.palm(side)
        wrist, goal = self.bone(side, "Hand$"), vec(to).astype(float) * self.k
        end = frame(vec(fingers), vec(facing_)) @ frame(along, out).T if fingers is not None and facing_ is not None else turn(tilt).astype(float) if tilt is not None else None
        at = goal
        for _ in range(4):
            parts = self._solve("arm", side, at, pole, end)
            hand = parts[0] @ parts[1] @ parts[2]
            at = goal - hand @ (middle - wrist)
        reached = at
        a, b, c = (self.bone(side, n) for n in LIMBS["arm"][:3])
        tip = a + parts[0] @ (b - a) + parts[0] @ parts[1] @ (c - b)
        self.carried = lambda q: hand @ (vec(q) - wrist) + tip
        self.short = float(np.linalg.norm(tip - reached))  # How far it fell short of the place, in case it was out of reach.
        return self._apply("arm", side, parts, pose)

    def step(self, side: str, to: Sequence[float], *, knee: Sequence[float] = (0, 0, 1), foot: Sequence[float] = (0, 0, 0), pose: str | None = None) -> "Folk":
        """Puts an ankle at a place."""
        s = 1 if side == "L" else -1
        parts = self._solve("leg", side, vec(to).astype(float) * self.k, vec(knee).astype(float) + vec((s * 0.12, 0, 0)), turn(foot).astype(float))
        return self._apply("leg", side, parts, pose)

    def _apply(self, limb: str, side: str, parts: Sequence[np.ndarray], pose: str | None) -> "Folk":
        own = LIMBS[limb]
        if pose:
            self.m.pose(pose, **{f"{name}{side}": angles(r) for name, r in zip(own[3:], parts)})
        else:
            self.p.settle({f" {side} {name}": r for name, r in zip(own[:3], parts)})
        return self

    def hang(self, *sides: str) -> "Folk":
        """Arms at rest by their sides."""
        for side in sides or "LR":
            s = 1 if side == "L" else -1
            self.grip(side, 0.32)
            self.reach(side, (s * 0.158, 0.47, 0.03), elbow=(s * 0.35, 0, -1), fingers=(s * 0.02, -1, 0.14), facing_=(-s, 0, -0.25))
        return self

    def mood(self, smile: float = 0.0, brow: float = 0.0, open_: float = 0.0, frown: float = 0.0) -> "Folk":
        """A smile (or, below 0, the opposite), worried brows, an open mouth, or brows drawn together."""
        k = 0.011
        return self.settle({"MJaw$": (open_ * 16, 0, 0)}, {
            "LMouthCorner": (0.28 * k * smile, 0.42 * k * smile, -0.16 * k * abs(smile)), "RMouthCorner": (-0.28 * k * smile, 0.42 * k * smile, -0.16 * k * abs(smile)),
            "MBottomLip": (0, 0.1 * k * smile, 0),
            "InnerEyebrow": (0, k * (0.4 * brow - 0.34 * frown), 0), "OuterEyebrow": (0, k * (0.1 * frown - 0.14 * brow), 0), "MMiddleEyebrow": (0, k * (0.3 * brow - 0.3 * frown), 0),
        })

    # --- done ------------------------------------------------------------------------------------

    def done(self, *, speaks: bool = True, holds: str = "") -> Model:
        """Everything is where it belongs: the model's own bones follow, and they get living eyes."""
        for own, pattern in self.p.groups:
            self.m.bones[own].at = self.p.at(PIVOTS.get(own, pattern)).copy()
        skin_ = self.p.rgb[self.head & self.flesh]
        lid = "#" + "".join(f"{int(np.clip(c, 0, 1) * 255):02x}" for c in np.median(skin_, axis=0) * 0.86)
        look(self.m, self.p, iris=self.iris, side=0, up=0, pupil=13, ring=33, size=0.97, deep=0.03, lid=Mat(lid, rough=0.5, fuzz=0, stuff="skin"), rim=Mat("#2c1c16", rough=0.6, fuzz=0), white="#dcd6cc", looks=self.looks, socket=True)
        if speaks:
            self.m.pose("b", jaw=(9, 0, 0))
        self.m.traits["folk"] = 1
        # How each bone is turned from the way it was when the motions of real people were recorded: see studio/motion.py.
        own = {name: next(i for i, n in enumerate(self.p.names) if re.search(HEART.get(name, PIVOTS.get(name, pattern)), n)) for name, pattern in self.p.groups if name != "jaw"}
        self.m.traits["made"] = {name: [round(q, 4) for q in _spin(self.p.spun[i])] for name, i in own.items()}
        if holds:  # Arms that do not swing when they walk.
            self.m.traits["holds"] = holds
        return self.m


# --- a boy who cried wolf ------------------------------------------------------------------------


def _shepherd(name: str, looks: tuple[str, str] = ("open", "open"), yaw: float = 14) -> Folk:
    """In an old brown jumper."""
    f = Folk(name, "boy", yaw, iris="#5c4428", looks=looks)
    p = f.p
    x, y, z = p.v.T
    jumper = p.calm(p.rgb[:, 2] > p.rgb[:, 0] * 1.6) & (y > 0.492) | (y > 0.52) & (y < 0.83) & (p.rgb[:, 2] > p.rgb[:, 0])
    jumper = p.calm((jumper | (np.abs(x) < 0.09) & (y > 0.52) & (y < 0.82)) & ~f.head & ~f.hands, 2)
    light = p.rgb @ vec((0.3, 0.4, 0.3))
    chest = (np.abs(x) < 0.08) & (y > 0.53) & (y < 0.8) & (z > 0)
    light = np.where(chest, np.median(light[jumper & ~chest]), light) / np.median(light[jumper & ~chest])
    p.rgb[jumper] = (np.array(Mat("#6c4e34").rgb) * np.clip(light, 0.5, 1.5)[:, None])[jumper]
    p.bare(jumper, Mat("#ffffff", rough=0.95, fuzz=0.6, stuff="knit"))
    return f


def _staff(f: Folk, bone: str, at: tuple[float, float], tall: float = 0.98) -> None:
    from people import _crook

    _crook(f.m, bone, *at, tall=tall, flip=True)


def _hold(f: Folk, side: str, bone: str, *things: tuple[Mat, Solid]) -> str:
    """Puts things into a hand, modelled where the hand is."""
    at = f.m.bone(bone, tuple(f.bone(side, "Hand$")), f"hand{side}")
    for mat, solid in things:
        f.m.solid(at, mat, solid)
    return at


@toy
def shepherd() -> Model:
    f = _shepherd("shepherd", ("open", "shut"))
    f.hang("L").grip("R", 0.92, 0.7)
    f.reach("R", (-0.215, 0.6, 0.13), elbow=(-0.6, -0.7, -0.4), fingers=(0.5, 0.1, 0.85), facing_=(0.85, 0, -0.5)).settle({"Neck": (3, 0, 2)}).mood(smile=0.4)
    crook = f.m.bone("crook", (-0.2, 0.27, 0.16))
    f.m.traits["tools"] = {"crook": "handR"}
    f.reach("L", (0.03, 0.885, 0.1), elbow=(0.7, -0.5, 0.2), fingers=(-0.6, 0.7, 0.2), facing_=(0, 0, -1), pose="b")
    m = f.done(holds="R")
    hand, _, _ = f.palm("R")
    _staff(f, crook, (float(hand[0]), float(hand[2])))
    m.pose("b", head=(-10, 0, 4))
    return m


@toy
def shepherd_shout() -> Model:
    f = _shepherd("shepherd-shout", ("open", "open"))
    f.mood(open_=1.1, brow=0.6).settle({"Neck": (-5, 0, 0), "Spine1$": (-3, 0, 0)})
    for side, s in (("L", 1), ("R", -1)):  # Hands cupped round the mouth.
        f.grip(side, 0.12).reach(side, (s * 0.05, 0.895, 0.105), elbow=(s * 0.8, -0.6, 0.1), fingers=(-s * 0.05, 0.75, 0.62), facing_=(-s * 0.9, 0.1, -0.3))
        f.reach(side, (s * 0.24, 0.8 if s < 0 else 0.88, 0.14), elbow=(s * 0.5, -0.8, -0.3), tilt=(-10, 0, -s * 40), pose="b")
    m = f.done(holds="LR")
    m.pose("b", head=(-8, 0, 6))
    return m


@toy
def shepherd_scared() -> Model:
    f = _shepherd("shepherd-scared", ("wide", "wide"))
    f.mood(brow=1.3, open_=0.5, smile=-0.6).settle({"Spine$": (4, 0, 0), "Neck": (4, 0, 0)})
    f.grip("R", 0.92, 0.7).reach("R", (-0.215, 0.6, 0.13), elbow=(-0.6, -0.7, -0.4), fingers=(0.5, 0.1, 0.85), facing_=(0.85, 0, -0.5))
    f.grip("L", 0.25).reach("L", (0.01, 0.8, 0.115), elbow=(0.7, -0.7, 0.1), fingers=(-0.8, 0.5, 0.1), facing_=(0, 0, -1))
    crook = f.m.bone("crook", (-0.2, 0.27, 0.16))
    f.m.traits["tools"] = {"crook": "handR"}
    for side, s in (("L", 1), ("R", -1)):
        f.reach(side, (s * 0.2, 0.93, 0.1), elbow=(s, -0.4, -0.2), fingers=(s * 0.2, 1, 0.1), facing_=(0, 0, 1), pose="b")
    m = f.done(holds="LR")
    hand, _, _ = f.palm("R")
    _staff(f, crook, (float(hand[0]), float(hand[2])))
    m.pose("b", crook=dict(r=(0, 0, 70), t=(-0.12, -0.24, 0.02)), head=(-6, 0, 0))
    return m


@toy
def shepherd_sorry() -> Model:
    f = _shepherd("shepherd-sorry", ("soft", "soft"))
    f.mood(smile=-0.7, brow=1.2).settle({"Neck": (12, 0, 3), "Spine1$": (4, 0, 0)})
    for side, s in (("L", 1), ("R", -1)):  # His hands do not know where to go.
        f.grip(side, 0.45).reach(side, (s * 0.026, 0.505, 0.12 + 0.012 * s), elbow=(s * 0.8, 0, -0.7), fingers=(-s * 0.62, -0.74, 0.25), facing_=(0, 0.1, -1))
        f.reach(side, (s * 0.12, 0.6, 0.2), elbow=(s * 0.7, -0.6, -0.4), fingers=(s * 0.25, 0.05, 1), facing_=(0, 1, 0.1), pose="b")
    m = f.done(speaks=False, holds="LR")
    m.pose("b", head=(5, 0, -8))
    return m


@toy
def baker() -> Model:
    f = Folk("baker", "cook", -14, iris="#4c3a24", looks=("open", "cross"))
    f.hang("R").grip("L", 0.9, 0.7).mood(frown=0.5)
    f.reach("L", (0.215, 0.72, 0.15), elbow=(0.6, -0.8, -0.2), fingers=(-0.5, 0.35, 0.8), facing_=(-0.8, 0, -0.6))
    hand, _, _ = f.palm("L")
    beech, way = timber("#b88c58", "y", 0.55), turn((-24, 0, -16))
    pin = _hold(f, "L", "pin", *((beech, q.moved((0, 0.135, 0)).moved(tuple(hand), way)) for q in (
        cylinder(0.019, 0.095, 0.006, 24), rod([(0, -0.155, 0), (0, 0.145, 0)], 0.0088, 10, 2), sphere((0.0115, 0.013, 0.0115), 10).moved((0, 0.147, 0)), sphere((0.0115, 0.013, 0.0115), 10).moved((0, -0.157, 0)))))
    for side, s in (("L", 1), ("R", -1)):  # Hands on hips.
        f.reach(side, (s * 0.112, 0.565, 0.045), elbow=(s, 0, -0.35), fingers=(-s * 0.3, -0.35, 0.9), facing_=(-s, 0.2, -0.2), pose="b")
    m = f.done(speaks=False, holds="L")
    m.pose("b", head=(4, 0, 0))
    m.only("a", pin)
    return m


@toy
def farmer() -> Model:
    f = Folk("farmer", "countryman", -20, iris="#3c2c1c", looks=("open", "cross"))
    f.hang("L").grip("R", 0.92, 0.7).mood(frown=0.3)
    f.reach("R", (-0.2, 0.62, 0.14), elbow=(-0.6, -0.7, -0.4), fingers=(0.5, 0.1, 0.85), facing_=(0.85, 0, -0.5))
    hand, _, _ = f.palm("R")
    x, _, z = (float(q) for q in hand)
    fork, ash, iron = f.m.bone("broom", (x, 0.3, z), "root"), timber("#a08058"), steel("#5c5c5c", 0.4)
    f.m.traits["tools"] = {"broom": "handR"}
    f.m.solid(fork, ash, rod([(x, 0.02, z), (x + 0.002, 0.4, z), (x, 0.74, z)], [0.0098, 0.0092, 0.009], 12, 20))
    f.m.solid(fork, iron, rod([(x, 0.7, z), (x, 0.77, z)], [0.0115, 0.008], 12, 3), rod([(x - 0.045, 0.79, z), (x, 0.772, z), (x + 0.045, 0.79, z)], 0.0042, 8, 12))
    for k in (-0.045, -0.015, 0.015, 0.045):
        f.m.solid(fork, iron, rod([(x + k, 0.783, z), (x + k * 1.06, 0.85, z + 0.008), (x + k * 1.02, 0.945, z - 0.012)], [0.0036, 0.0032, 0.001], 8, 14))
    f.reach("L", (0.27, 0.72, 0.16), elbow=(0.4, -0.9, -0.2), fingers=(0.5, 0.1, 0.8), facing_=(-0.1, 1, 0), pose="b")
    m = f.done(speaks=False, holds="R")
    m.pose("b", head=(-4, 24, 0))
    return m


# --- a girl with a sunflower ---------------------------------------------------------------------


def _girl(name: str, looks: tuple[str, str] = ("open", "open"), yaw: float = 10) -> Folk:
    f = Folk(name, "girl", yaw, iris="#5c7484", looks=looks)
    p = f.p
    top = p.calm((p.rgb[:, 0] > 0.35) & (p.rgb[:, 1] < p.rgb[:, 0] * 0.4) & (p.v[:, 1] > 0.4), 1)
    light = p.rgb.max(axis=1) / np.median(p.rgb[top].max(axis=1))
    p.rgb[top] = (np.array(Mat("#c89428").rgb) * np.clip(light, 0.4, 1.4)[:, None])[top]
    # Her hair is so fair that from across the page there seemed to be none. Its front edge is the colour of her brow, so that goes by height.
    brow = p.eyes[:, 1].mean() + 0.052 * f.k
    hair = np.maximum(f.head & ~f.flesh, f.head * smooth(p.v[:, 1], brow - 0.006, brow + 0.012))[:, None]
    p.rgb = (p.rgb * (1 - hair) + p.rgb * vec((0.5, 0.31, 0.2)) * hair).astype(F)
    return f.mood(smile=0.7)


@toy
def gardener() -> Model:
    f = _girl("gardener", ("open", "soft"), 24)
    f.hang("R").grip("L", 0.95, 0.7)
    f.reach("L", (0.19, 0.6, 0.15), elbow=(0.5, -0.4, -0.8), fingers=(-0.15, -0.95, 0.2), facing_=(-0.2, 0.1, -1))
    m, tin = f.m, steel("#8c9494", 0.42)
    x, y, z = (float(q) for q in f.palm("L")[0])
    cy = y - 0.13
    handle = [(x, cy + 0.045, z - 0.056), (x, cy + 0.112, z - 0.048), (x, y - 0.002, z), (x, cy + 0.115, z + 0.04), (x, cy + 0.05, z + 0.055)]
    spout = [(x, cy - 0.035, z + 0.05), (x, cy + 0.02, z + 0.115), (x, cy + 0.07, z + 0.175)]
    end, way = vec(spout[2]), unit(vec(spout[2]) - vec(spout[1]))
    can = _hold(
        f, "L", "can",
        (tin, lathe([(0, -0.062), (0.055, -0.062), (0.058, -0.058), (0.0585, -0.05), (0.056, -0.046), (0.056, 0.045), (0.0585, 0.049), (0.0585, 0.055), (0.056, 0.058), (0.052, 0.056), (0.052, -0.05), (0, -0.05)][::-1], 32, 40).moved((x, cy, z))),
        (tin, rod(handle, 0.0052, 9, 26)), (tin, rod(spout, [0.0155, 0.0115, 0.009], 12, 10)), (tin, rod([(x, cy + 0.045, z + 0.055), (x, cy + 0.045, z + 0.142)], 0.003, 6, 2)),
        (BRASS, lathe([(0.0085, -0.012), (0.026, 0.012), (0.027, 0.017), (0, 0.021)], 24, 40, "z").moved(tuple(end), facing(way))),
        *((tin, ring(0.0585, 0.002, 30, 6).moved((x, cy + k, z))) for k in (-0.02, 0.02)),
    )
    f.reach("L", (0.17, 0.66, 0.2), elbow=(0.6, -0.5, -0.6), tilt=(40, 0, 0), pose="b")
    rose, down = f.carried(end + way * 0.02), f.carried(end + way) - f.carried(end)
    pour = m.bone("pour", tuple(rose), "root")
    g = np.random.default_rng(3)
    for i in range(26):  # Fine streams from the rose, breaking into drops.
        a, q = i * 2.4, math.sqrt((i + 0.5) / 26)
        side_ = vec((math.sin(a), 0, math.cos(a))) * q
        s0 = rose + side_ * 0.02
        out = (vec((0, 0, 0.1)) + side_ * 0.05) * g.uniform(0.85, 1.15)
        line = [s0, s0 + out * 0.4 + down * 0.03 - vec((0, 0.03, 0)), s0 + out * 0.8 - vec((0, 0.16, 0)), vec((s0[0] + out[0] * 1.15, 0.012, s0[2] + out[2] * 1.15))]
        pts = curve([tuple(q_) for q_ in line], 15)
        cut_ = int(g.integers(6, 10))
        m.solid(pour, WATER, rod([tuple(q_) for q_ in pts[:cut_]], [0.0022, 0.0017], 5, 6))
        for q_ in pts[cut_ + 1:]:
            m.solid(pour, WATER, sphere((0.0024, 0.005, 0.0024), 5).moved(tuple(q_ + g.normal(0, 1, 3) * vec((0.003, 0.014, 0.003)))))
    m.only("b", pour)
    f.done(speaks=False, holds="L")
    m.pose("b", head=(9, 6, -4))
    return m


@toy
def gardener_seeds() -> Model:
    f = _girl("gardener-seeds", ("open", "open"))
    f.settle({"Neck": (6, 0, 0)})
    for side, s in (("L", 1), ("R", -1)):  # Two hands make a bowl.
        f.grip(side, 0.3, 0.1).reach(side, (s * 0.03, 0.66, 0.155), elbow=(s * 0.7, -0.6, -0.4), fingers=(-s * 0.55, 0.12, 0.8), facing_=(-s * 0.35, 0.94, 0))
        f.reach(side, (s * 0.2, 0.96, 0.1), elbow=(s, -0.5, 0), fingers=(s * 0.3, 0.9, 0.2), facing_=(-s * 0.3, 0.2, 0.9), pose="b")
    m = f.m
    heap, air = m.bone("heap", (0, 0.68, 0.17), "torso"), m.bone("spinseeds", (0, 0.98, 0.05), "torso")
    g = np.random.default_rng(5)
    husk, stripe = Mat("#3a322c", rough=0.6, fuzz=0, stuff="plain"), Mat("#c8c0b0", rough=0.6, fuzz=0, stuff="plain")
    for i in range(74):
        a, q = g.uniform(0, 6.283), 0.04 * math.sqrt(g.random())
        where = (heap, vec((math.sin(a) * q, 0.683 + 0.012 * (1 - (q / 0.04) ** 2) + g.uniform(0, 0.004), 0.165 + math.cos(a) * q * 0.8))) if i < 48 else (air, vec((g.normal(0, 0.12), 1.06 + g.normal(0, 0.05), 0.05 + g.normal(0, 0.1))))
        way = turn(tuple(g.uniform(-30 if i < 48 else 0, 30 if i < 48 else 360, 3) + vec((0, g.uniform(0, 360), 0))))
        m.solid(where[0], husk, sphere((0.0034, 0.0019, 0.0062), 8).moved(tuple(where[1]), way))
        m.solid(where[0], stripe, sphere((0.0009, 0.0021, 0.0056), 6).moved(tuple(where[1]), way))
    m.only("a", heap).only("b", air)
    m.traits["spinseeds"] = "y"
    f.done(holds="LR")
    m.pose("b", head=(-16, 0, 5))
    return m


# --- the man in the coat -------------------------------------------------------------------------

WOOL = Mat("#ffffff", rough=0.95, fuzz=0.7, stuff="cloth")


def _wear(f: Folk, v: np.ndarray, n: np.ndarray, faces: np.ndarray, rgb: np.ndarray, weight: np.ndarray, mat: Mat, bone: str | None) -> None:
    """A garment that bends with the body, or hangs stiffly from one bone of the model."""
    f.m.pelts.append(Pelt(
        "garment", v.astype(F), n.astype(F), faces, rgb.astype(F), np.zeros(len(v), dtype=F), np.zeros((len(v), 3), dtype=F) + vec((0, -1, 0)), np.zeros(len(v), dtype=np.int64), [mat],
        np.zeros(len(v), dtype=np.uint8), np.zeros((0, 4)), f.p.names, f.p.joints, weight.astype(F), [(bone, "")] if bone else f.p.groups,
    ))


def _sheet(f: Folk, at, rows: int, cols: int, hex: str, lean_: float, mat: Mat, bone: str | None) -> None:
    """Cloth given by a formula, with two sides. `at` turns two shares from 0 to 1 into places; it hangs from the hips, and follows the legs a little further down."""
    u, w = np.meshgrid(np.linspace(0, 1, rows + 1), np.linspace(0, 1, cols + 1), indexing="ij")
    p = at(u, w)
    n = unit(np.cross(np.gradient(p, axis=1), np.gradient(p, axis=0)))
    if (n[rows // 2, cols // 2] @ (p[rows // 2, cols // 2] * vec((1, 0, 1)))) < 0:
        n = -n
    i, j = np.meshgrid(np.arange(rows), np.arange(cols), indexing="ij")
    q = (i * (cols + 1) + j).ravel()
    faces = np.concatenate([np.stack([q, q + cols + 1, q + 1], 1), np.stack([q + cols + 1, q + cols + 2, q + 1], 1)])
    a, b, c = (p.reshape(-1, 3)[faces[:, k]] for k in range(3))
    if (np.cross(b - a, c - a) * n.reshape(-1, 3)[faces[:, 0]]).sum() < 0:
        faces = faces[:, ::-1]
    v, m_ = p.reshape(-1, 3), n.reshape(-1, 3)
    both = np.concatenate([v, v - m_ * 0.004])
    shade = 0.86 + 0.2 * noise(both.astype(F), 60, 4)[:, None]
    names = f.p.names
    find = lambda r: next(k for k, q_ in enumerate(names) if re.search(r, q_))  # noqa: E731
    weight = np.zeros((len(both), len(names)))
    legs = np.tile(u.ravel(), 2) * lean_
    left = smooth(both[:, 0], -0.05, 0.05)
    weight[:, find("L Thigh")], weight[:, find("R Thigh")], weight[:, find("Pelvis")] = legs * left, legs * (1 - left), 1 - legs
    _wear(f, both, np.concatenate([m_, -m_]), np.concatenate([faces, faces[:, ::-1] + len(v)]), np.array(Mat(hex).rgb) * shade, weight, mat, bone)


def overcoat(f: Folk, hex: str, bone: str | None = None, hem: float = 0.3) -> None:
    """A long belted coat, cut to the body underneath."""
    p = f.p
    arms = p.pull("UpperArm|Forearm|Clavicle") > 0.4
    mine = (arms | (p.pull("Spine|Pelvis|Neck|UpperArm|Forearm|Clavicle") > 0.5)) & ~f.hands & ~f.head & ((p.v[:, 1] > 0.545) | arms)
    keep = p.f[mine[p.f].all(axis=1)]
    used, faces = np.unique(keep, return_inverse=True)
    v, n = p.v[used], p.n[used]
    loose = 0.013 + 0.007 * noise(v, 26, 8) + 0.004 * smooth(p.pull("Forearm")[used], 0.2, 0.8)
    shade = 0.84 + 0.24 * noise(v, 60, 4)
    _wear(f, v + n * loose[:, None], n, faces.reshape(-1, 3), np.array(Mat(hex).rgb) * shade[:, None], p.weight[used], WOOL, bone)
    if not bone:  # Nobody will ever see what is underneath.
        under = mine & (p.pull("Forearm") < 0.7) & (p.v[:, 1] < 0.8)
        p.f = p.f[~under[p.f].all(axis=1)]
    body = p.v[(p.pull("Spine|Pelvis") > 0.8) & (np.abs(p.v[:, 1] - 0.57) < 0.015)]
    wide, deep_, back = np.abs(body[:, 0]).max() + 0.017, np.ptp(body[:, 2]) / 2 + 0.018, (body[:, 2].max() + body[:, 2].min()) / 2

    def skirt(u: np.ndarray, w: np.ndarray) -> np.ndarray:
        a = 0.1 + w * (2 * np.pi + 0.22)
        flare = u**0.9
        fold = 0.007 * np.sin(a * 7 + 1.3) * flare + 0.004 * np.sin(a * 13 + 0.4) * flare
        r1, r2 = wide + 0.034 * flare + fold, deep_ + 0.05 * flare + fold + 0.0035 * (w - 0.5)
        return np.stack([np.sin(a) * r1, 0.585 - (0.585 - hem) * u + 0.004 * np.sin(a * 2), back + np.cos(a) * r2], axis=2)

    _sheet(f, skirt, 18, 84, hex, 0.42, WOOL, bone)

    def collar(u: np.ndarray, w: np.ndarray) -> np.ndarray:  # Turned up against the wind.
        a = 0.42 + w * (2 * np.pi - 0.84)
        r = 0.058 + 0.012 * u + 0.012 * np.cos(a) * (1 - u)
        return np.stack([np.sin(a) * r, 0.826 + 0.018 * np.cos(a) * -1 + 0.052 * u * (1 - 0.35 * np.cos(a)), -0.012 + np.cos(a) * r], axis=2)

    _sheet(f, collar, 6, 44, hex, 0.0, WOOL, bone or None)
    f.m.pelts[-1].weight[:] = p.weight[np.linalg.norm(p.v - p.at("Spine2"), axis=1).argmin()]
    at = bone or "torso"
    leather, turn_ = hidebound("#2c1c12"), np.linspace(0, 2 * np.pi, 61)
    for y in (0.572, 0.58):
        f.m.solid(at, leather, rod([(math.sin(a) * (wide + 0.004), y, back + math.cos(a) * (deep_ + 0.004)) for a in turn_], 0.0062, 8, 90))
    front = back + deep_ + 0.011
    f.m.solid(at, BRASS, *(rod([(x0, y0, front), (x1, y1, front)], 0.0022, 6, 1) for x0, y0, x1, y1 in ((-0.013, 0.563, 0.013, 0.563), (-0.013, 0.589, 0.013, 0.589), (-0.013, 0.563, -0.013, 0.589), (0.013, 0.563, 0.013, 0.589))))
    for y in (0.62, 0.67, 0.72):
        for s in (1, -1):
            hits = p.v[(np.abs(p.v[:, 0] - s * 0.03) < 0.012) & (np.abs(p.v[:, 1] - y) < 0.012)]
            f.m.solid(at, BUTTON, sphere((0.0062, 0.0062, 0.003), 10).moved((s * 0.03, y, float(hits[:, 2].max()) + 0.018)))


BUTTON = horn("#2c1c14", 0.4)


def _man(name: str, looks: tuple[str, str], yaw: float = 16) -> Folk:
    return Folk(name, "man", yaw, iris="#4c5c68", looks=looks)


def _muffler(f: Folk, hex: str = "#8c2c24") -> None:
    c = f.m.clay(k=0.012, detail=90, tris=1800, joint=0.006)
    red = knitted(hex)
    c.ring("torso", (0, 0.836, 0.0), 0.056, 0.019, red, rot=(14, 0, 4))
    c.tube("torso", [(0.022, 0.83, 0.06), (0.03, 0.78, 0.085), (0.032, 0.7, 0.092)], [0.014, 0.017, 0.018], red, 8)
    c.weather(0.004, 60, 3)


@toy
def traveller() -> Model:
    f = _man("traveller", ("open", "open"))
    f.hang().mood(smile=0.4)
    overcoat(f, "#3c4048")
    _muffler(f)
    f.reach("L", (0.24, 0.98, 0.08), elbow=(1, -0.3, 0), fingers=(0.1, 1, 0), facing_=(0, 0, 1), pose="b")
    m = f.done()
    m.pose("b", head=(-6, 0, -5))
    return m


@toy
def traveller_cold() -> Model:
    f = _man("traveller-cold", ("soft", "shut"))
    f.settle({"Spine1$": (7, 0, 0), "Neck": (9, 0, 0), "[LR] Clavicle": (0, 0, 0)}).mood(brow=0.9, smile=-0.5)
    for side, s in (("L", 1), ("R", -1)):  # Holding himself tight.
        f.grip(side, 0.35).reach(side, (-s * 0.055, 0.7 + 0.03 * s, 0.135 + 0.012 * s), elbow=(s * 0.8, -0.7, 0.3), fingers=(-s * 0.92, 0.32, 0.1), facing_=(-s * 0.1, 0, -1))
    overcoat(f, "#3c4048")
    _muffler(f)
    m = f.done(speaks=False, holds="LR")
    m.pose("b", head=(9, -14, 0), body=(6, 0, -8))
    m.traits["shivers"] = 1
    return m


@toy
def traveller_warm() -> Model:
    f = _man("traveller-warm", ("shut", "open"))
    f.hang("L").mood(smile=0.8).grip("R", 0.2)
    f.reach("R", (-0.055, 0.955, 0.075), elbow=(-0.9, 0.1, 0.4), fingers=(0.75, 0.5, 0), facing_=(0.1, 0, -1))
    coat_ = f.m.bone("coat", (0, 0.5, 0), "body")
    overcoat(f, "#3c4048", coat_)
    f.reach("L", (0.17, 0.64, 0.12), elbow=(0.6, -0.8, -0.3), fingers=(-0.5, 0.05, 0.9), facing_=(-0.3, 0.8, 0), pose="b")
    where = f.carried(f.palm("L")[0])
    f.reach("R", (-0.24, 0.94, 0.1), elbow=(-1, -0.3, 0), fingers=(-0.2, 1, 0), facing_=(0, 0, 1), pose="b")
    # Over his arm, folded once.
    held = f.m.bone("held", tuple(where), "torso")
    x, y, z = (float(q) for q in where)

    def draped(u: np.ndarray, w: np.ndarray) -> np.ndarray:
        s_ = (u - 0.46) * 0.6  # How far along the cloth from where it lies on the arm.
        over, down = 0.034 + 0.006 * np.sin(w * 17), np.maximum(np.abs(s_) - 0.05, 0)
        bulge = 0.012 * np.sin(w * 15 + 1) * np.minimum(down * 8, 1)
        out = np.where(np.abs(s_) < 0.05, over * np.sin(s_ / 0.05 * np.pi / 2), np.sign(s_) * (over + 0.02 * down)) + bulge * np.sign(s_)
        top = 0.032 * np.cos(np.clip(s_ / 0.05, -1, 1) * np.pi / 2)
        return np.stack([x + 0.012 + out, y - 0.006 + top - down + 0.01 * np.sin(w * 6) * np.minimum(down * 6, 1), z - 0.125 + (w * 0.135) * (1 + 0.35 * down / 0.2) - 0.02 * down], axis=2)

    _sheet(f, draped, 40, 26, "#3c4048", 0.0, WOOL, held)
    f.m.only("a", coat_).only("b", held)
    m = f.done(speaks=False, holds="R")
    m.pose("b", head=(-6, 0, 5))
    return m


# --- firefighters --------------------------------------------------------------------------------


@toy
def firefighter_slide() -> Model:
    """Sliding down a pole. The pole is a model of its own, called "fire-pole", so that it stays where it is."""
    f = Folk("firefighter-slide", "firefighter-dark", 18, iris="#3c2c1c")
    f.settle({"Pelvis": (4, -34, 0), "Neck": (0, 18, 0)}).mood(smile=0.7)
    f.p.shift((-0.03, 0.15, 0.06))
    x, z = -0.19, 0.26
    f.grip("R", 0.8, 0.6).reach("R", (x, 1.0, z - 0.02), elbow=(-0.9, -0.5, 0.2), fingers=(0.6, 0.35, 0.6), facing_=(-0.1, 0, 1))
    f.grip("L", 0.8, 0.6).reach("L", (x + 0.012, 0.84, z - 0.02), elbow=(0.5, -0.9, 0.3), fingers=(-0.8, 0.3, 0.4), facing_=(-0.35, 0, 0.9))
    f.step("L", (x + 0.05, 0.3, z + 0.03), knee=(0.4, 0.5, 1), foot=(34, -30, 0)).step("R", (x - 0.07, 0.22, z - 0.03), knee=(-0.5, 0.5, 1), foot=(34, -30, 0))
    f.reach("L", (0.24, 1.08, 0.12), elbow=(1, -0.4, 0), fingers=(0.2, 1, 0), facing_=(0, 0, 1), pose="b")
    m = f.done(holds="LR")
    m.pose("b", head=(-4, 0, 0))
    return m


@toy
def firefighter_climb() -> Model:
    f = Folk("firefighter-climb", "firefighter-tan", 56, iris="#2c1c12")  # Seen from the side, or the ladder would hide them.
    m = f.m
    ladder = m.bone("ladder", (0, 0.5, 0.2), "root")
    alloy = steel("#a8adb0", 0.34)
    lean_ = lambda y: 0.225 - (y - 0.1) * 0.12  # noqa: E731
    rung = lambda i: 0.08 + i * 0.125  # noqa: E731
    for s in (-1, 1):
        a, e = vec((s * 0.135, 0.0, lean_(0.0))), vec((s * 0.135, 1.24, lean_(1.24)))
        m.solid(ladder, alloy, block((0.008, 0.622, 0.016), 0.003).moved((a + e) / 2, (-math.degrees(math.atan(0.12)), 0, 0)))
        m.solid(ladder, RUBBER, block((0.011, 0.014, 0.02), 0.004).moved(a + vec((0, 0.012, 0))))
    for i in range(10):
        m.solid(ladder, alloy, cylinder(0.0078, 0.131, 0.002, 12, "x").moved((0, rung(i), lean_(rung(i)))))
    f.p.shift((0, 0.17, 0.0))
    f.settle({"Neck": (-6, -24, 0)}).mood(smile=0.4)
    for side, s, hand, foot in (("L", 1, 8, 2), ("R", -1, 7, 1)):
        f.grip(side, 0.86, 0.5).reach(side, (s * 0.075, rung(hand) + 0.004, lean_(rung(hand)) - 0.02), elbow=(s * 0.7, -0.8, -0.2), fingers=(0, 0.72, 0.6), facing_=(0, -0.3, 1))
        f.step(side, (s * 0.06, rung(foot) + 0.058, lean_(rung(foot)) - 0.035), knee=(s * 0.35, 0.2, 1))
    f.reach("L", (0.27, 0.98, 0.0), elbow=(1, -0.4, -0.2), fingers=(0.3, 1, 0), facing_=(0.2, 0, 1), pose="b")
    f.step("L", (0.06, rung(3) + 0.058, lean_(rung(3)) - 0.035), knee=(0.35, 0.2, 1), pose="b")
    f.done(holds="LR")
    m.pose("b", head=(-6, -10, 0))
    return m


@toy
def firefighter_hose() -> Model:
    f = Folk("firefighter-hose", "firefighter-light", 6, iris="#4c5c44")
    m = f.m
    f.settle({"Pelvis": (0, 22, 0), "Neck": (0, 8, 0), "Spine1$": (5, 0, 0)}).mood(frown=0.2)
    left, right = vec((0.215, 0.6, 0.2)), vec((0.015, 0.555, 0.15))
    way = unit(vec((0.2, 0.045, 0.05)))
    f.grip("L", 0.7, 0.5).reach("L", left - vec((0, 0.026, 0)), elbow=(0.6, -0.8, -0.2), fingers=(0.2, 0.05, 1), facing_=(0, 1, 0))
    f.grip("R", 0.7, 0.5).reach("R", right + vec((0, 0.0, -0.028)), elbow=(-0.8, -0.4, -0.6), fingers=(0.9, -0.1, 0.35), facing_=(0.1, 0.1, 1))
    f.step("L", (0.12, 0.06, 0.09), foot=(0, 20, 0)).step("R", (-0.085, 0.06, -0.1), foot=(0, 6, 0))
    canvas = Mat("#8c7c5c", rough=0.95, fuzz=0.2, stuff="cloth")
    hose = m.bone("hose", (0.1, 0.55, 0.17), "torso")
    tip = left + way * 0.045
    path = [(-0.5, 0.03, -0.2), (-0.36, 0.03, 0.02), (-0.22, 0.09, 0.12), (-0.12, 0.38, 0.13), tuple(right), tuple(left), tuple(tip)]
    m.solid(hose, canvas, rod(path, 0.021, 14, 60))
    m.solid(hose, BRASS, lathe([(0, 0.12), (0.011, 0.12), (0.0135, 0.115), (0.0135, 0.104), (0.0118, 0.098), (0.018, 0.036), (0.0245, 0.03), (0.0245, 0.016), (0.0225, 0.012), (0.0225, -0.01), (0, -0.01)], 26, 40, "z").moved(tuple(tip), facing(way)))
    spray = m.bone("spray", tuple(tip + way * 0.12), "torso")
    g = np.random.default_rng(6)
    for i in range(22):
        a, q = i * 2.4, math.sqrt((i + 0.5) / 22)
        s0 = tip + way * 0.12
        spread = vec((0, math.cos(a), math.sin(a))) * q
        pts = curve([tuple(s0), tuple(s0 + vec((0.2, 0.05, 0.05)) + spread * 0.016), tuple(s0 + vec((0.42, 0.045, 0.1)) + spread * 0.05), tuple(s0 + vec((0.62, -0.08, 0.15)) + spread * 0.1)], 24)
        cut_ = int(g.integers(8, 14))
        m.solid(spray, WATER, rod([tuple(q_) for q_ in pts[:cut_]], [0.0036, 0.003], 5, 8))
        for q_ in pts[cut_:]:
            z_ = g.uniform(0.0025, 0.0065)
            m.solid(spray, WATER if g.random() < 0.75 else FROTH, sphere((z_ * 1.7, z_, z_), 5).moved(tuple(q_ + g.normal(0, 0.01, 3))))
    m.only("b", spray)
    f.done(speaks=False, holds="LR")
    m.pose("b", body=(-3, 0, 2))
    return m


# --- the astronaut -------------------------------------------------------------------------------

SUIT = [
    ("body", ""), ("torso", "hips|spine"), ("torso.head", "head"), ("torso.armL", "armL$"), ("armL.elbowL", "armL2$"), ("torso.armR", "armR$"), ("armR.elbowR", "armR2$"),
    ("legL", "legL$"), ("legL.kneeL", "legL2$"), ("kneeL.footL", "legL3$"), ("legR", "legR$"), ("legR.kneeR", "legR2$"), ("kneeR.footR", "legR3$"),
]


def _like_people(m: Model) -> None:
    """For a body with a skeleton of its own: how its limbs are turned from those of the people whose motions were recorded."""
    with np.load(FOUND / "man.npz") as box:
        them = {str(n): j[:3].astype(float) for n, j in zip(box["names"], box["joints"])}
    where = lambda q: next(v for n, v in them.items() if n.endswith(q))  # noqa: E731
    m.traits["made"] = {name: [0.0, 0.0, 0.0, 1.0] for name in ("body", "torso", "head", "footL", "footR")}
    for side in "LR":
        ends = {f"{side} Hand": m.bones[f"elbow{side}"].at + (m.bones[f"elbow{side}"].at - m.bones[f"arm{side}"].at) + vec((0, 0, 0.1))}
        for own, below, a, b in (("arm", "elbow", "UpperArm", "Forearm"), ("elbow", None, "Forearm", "Hand"), ("leg", "knee", "Thigh", "Calf"), ("knee", "foot", "Calf", "Foot")):
            there = unit(where(f"{side} {b}") - where(f"{side} {a}"))
            here = unit((m.bones[f"{below}{side}"].at if below else ends[f"{side} Hand"]).astype(float) - m.bones[f"{own}{side}"].at.astype(float))
            half = unit(there + here)
            m.traits["made"][f"{own}{side}"] = [*(round(float(q), 4) for q in np.cross(there, half)), round(float(there @ half), 4)]


def _astronaut(name: str, yaw: float, bare_in: str = "") -> tuple[Model, Pelt]:
    """The suit is after the one by specter. In one of the poses the helmet can be off, and then there is a girl inside."""
    m = Model(name, yaw=yaw)
    p = pelt(m, "spacesuit", SUIT, Mat("#ffffff", rough=0.82, fuzz=0.25, stuff="cloth"))
    m.traits["folk"] = 1
    x, y, z = p.v.T
    light = (p.rgb @ vec((0.35, 0.4, 0.25)))[:, None]
    p.rgb = (np.array(Mat("#e4e2dc").rgb) * np.clip(light / np.median(light), 0.7, 1.1) * (0.94 + 0.12 * noise(p.v, 30, 4))[:, None]).astype(F)
    cloth_ = p.made("Mat_2")
    # Red bands round the arms and the legs, grey soles, gloves and fittings.
    along = p.pull("armL|armR")
    p.tint(cloth_ * smooth(-np.abs(y - 0.69), -0.016, -0.011) * (along > 0.5), "#b02c20").tint(cloth_ * smooth(-np.abs(y - 0.4), -0.014, -0.009) * (y < 0.5), "#b02c20")
    p.tint(cloth_ * (y < 0.028), "#5c5c60").tint(p.calm(cloth_ & (along > 0.5) & (np.hypot(x, z * 0.2) > 0.235), 2) * 1.0, "#9ca0a4", 0.8)
    helmet_, visor, pack = p.made("Mat_1"), p.made("Glass"), p.made("^material$")
    p.bare(helmet_, Mat("#ffffff", rough=0.28, fuzz=0, stuff="gloss")).bare(pack, Mat("#ffffff", rough=0.55, fuzz=0, stuff="gloss"))
    inner = visor[p.f].all(axis=1)  # The glass was made to be looked through from inside.
    p.f[inner] = p.f[inner][:, ::-1]
    p.n[visor] *= -1
    p.tint(visor * 1.0, "#c89030").bare(visor, Mat("#ffffff", rough=0.06, metal=0.85, fuzz=0, stuff="gloss"))
    on = helmet_ | visor
    whole = p.f
    p.f = whole[~on[whole].any(axis=1) & ~(p.v[:, 1] > 0.9)[whole].any(axis=1)]
    hat = m.bone("helmet", tuple(p.at("head")), "head")
    alone = lambda bone: Pelt("helmet", p.v, p.n, whole[on[whole].all(axis=1)], p.rgb, p.long, p.lie, p.what, p.mats, p.part, np.zeros((0, 4)), p.names, p.joints, p.weight, [(bone, "")])  # noqa: E731
    m.pelts.append(alone(hat))
    for q, own, at in ((0.72, "#b83428", -0.03), (0.72, "#2c5cac", 0.0), (0.72, "#d8b038", 0.03)):  # Buttons on the box in front.
        front = p.v[(np.abs(x - at) < 0.012) & (np.abs(y - q) < 0.012)][:, 2].max()
        m.solid("torso", Mat(own, rough=0.3, fuzz=0, stuff="gloss"), cylinder(0.007, 0.004, 0.001, 14, "z").moved((at, q, float(front) + 0.002)))
    if bare_in:
        m.only("b" if bare_in == "a" else "a", hat)
        k = 0.98
        her = pelt(m, "girl", [("head.face", "")], CLOTH, scale=k, pivots={"face": "Neck"})
        head_, _, flesh = _stuff(her, k)
        her.f = her.f[(head_ & (her.v[:, 1] > 0.83 * k))[her.f].all(axis=1)]
        down = vec((0, 0.79 - 0.83 * k, 0.012))
        her.shift(down)
        her.settle({"EyeBlinkTop": np.eye(3)}, {"EyeBlinkTop": (0, -0.0032, 0.0008), "EyeBlinkBottom": (0, 0.0007, 0.0004), "LMouthCorner": (0.003, 0.0046, -0.0018), "RMouthCorner": (-0.003, 0.0046, -0.0018)})
        m.bones["face"].at = her.at("Neck").copy()
        lid = "#" + "".join(f"{int(np.clip(c, 0, 1) * 255):02x}" for c in np.median(her.rgb[head_ & flesh], axis=0) * 0.86)
        look(m, her, iris="#5c7484", side=0, up=0, pupil=13, ring=33, size=0.97, deep=0.03, lid=Mat(lid, rough=0.5, fuzz=0, stuff="skin"), rim=Mat("#2c1c16", rough=0.6, fuzz=0), white="#dcd6cc", socket=True, bone="face")
        m.only(bare_in, "face")
        spare = m.bone("spare", tuple(p.at("armL2")), "elbowL")
        held = alone(spare)
        turned = turn((-14, 30, 0))
        middle = held.v[np.unique(held.f)].mean(axis=0)
        hand = p.v[p.pull("armL2") > 0.9]
        hand = hand[hand[:, 1].argmin()]
        held.v, held.n = ((held.v - middle) @ turned.T + hand + vec((-0.02, 0.0, 0.085))).astype(F), (held.n @ turned.T).astype(F)
        m.pelts.append(held)
        m.only(bare_in, spare)
    _like_people(m)
    return m, p


@toy
def astronaut() -> Model:
    m, _ = _astronaut("astronaut", 16, "a")
    m.pose("a", armL=(-24, 0, 6), elbowL=(-34, -10, 0), armR=(4, 0, 12), elbowR=(-10, 0, 0))
    m.pose("b", armL=(-16, 0, 62), elbowL=(-20, 0, 74), armR=(4, 0, 12), elbowR=(-10, 0, 0), head=(-4, 0, 5))
    m.traits["holds"] = "L"
    return m


@toy
def astronaut_bounce() -> Model:
    m, p = _astronaut("astronaut-bounce", 20)
    hand = p.v[p.pull("armR2") > 0.9]
    x, y, z = (float(q) for q in hand[hand[:, 1].argmin()] + vec((0.012, 0.03, 0.0)))
    flag = m.bone("flag", tuple(p.at("armR2")), "elbowR")
    m.solid(flag, STEEL, rod([(x, y - 0.3, z), (x, y + 0.5, z)], 0.0052, 10, 2), rod([(x, y + 0.485, z), (x - 0.23, y + 0.485, z)], 0.003, 8, 2))
    n, k = 25, 15
    u, t = np.meshgrid(np.linspace(0, 1, n), np.linspace(0, 1, k), indexing="ij")
    v = np.stack([x - 0.226 * u, y + 0.484 - 0.15 * t, z + 0.007 * np.sin(u * 11 + t * 2)], axis=-1).reshape(-1, 3)
    normal = unit(np.stack([0.4 * np.cos(u * 11 + t * 2), np.zeros_like(u), np.ones_like(u)], axis=-1).reshape(-1, 3)).astype(F)
    f = np.array([q for a in range(n - 1) for b in range(k - 1) for q in ((a * k + b, (a + 1) * k + b, a * k + b + 1), (a * k + b + 1, (a + 1) * k + b, (a + 1) * k + b + 1))])
    away = np.hypot((u - 0.5) * 1.5, t - 0.5).reshape(-1)
    ray = 0.17 + 0.07 * (np.cos(np.arctan2(t - 0.5, (u - 0.5) * 1.5) * 12) > 0).reshape(-1)
    tone = np.where((away < ray)[:, None], np.array(Mat("#e0b040").rgb), np.array(Mat("#24407c").rgb)).astype(F)
    m.solid(flag, Mat("#ffffff", rough=0.8, fuzz=0.3, stuff="cloth"), Solid(v.astype(F), normal, f, tone), Solid((v - normal * 0.002).astype(F), -normal, f[:, ::-1], tone))
    m.pose("a", armR=(-14, 0, -10), elbowR=(-22, 0, 0), armL=(0, 0, 14), elbowL=(-14, 0, 0))
    m.pose("b", armR=(-14, 0, -34), elbowR=(-22, 0, 0), armL=(-6, 0, 58), elbowL=(-10, 0, 20), legL=(-34, 0, 6), kneeL=(46, 0, 0), legR=(12, 0, -5), kneeR=(34, 0, 0), head=(-6, 0, 5))
    m.traits["holds"] = "R"
    return m
