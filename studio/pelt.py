"""Real animals in the studio. `studio/tame.py` posed them and looked up their coats; here they get living fur, eyes that can
look and blink, and the few strong bones that a scene moves."""
from __future__ import annotations

import re
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Callable, Sequence

import numpy as np

from anatomy import DARK_SKIN, EYEBALL, GLINT, LIDS, _eyeball, _lid, about, angles, ring_, unit
from bake import HAIR_MOST, Baked, _strongest, _surface
from clay import F, Mat, Model, Solid, code, facing, noise, sphere, vec

FOUND = Path(__file__).resolve().parent / "found"


@dataclass
class Pelt:
    """The skin of a real animal, on its way to becoming a character. Change `rgb`, `long`, `v` and `what` before it is baked."""

    name: str
    v: np.ndarray
    n: np.ndarray
    f: np.ndarray
    #: The colour of its coat at every point.
    rgb: np.ndarray
    #: How long its hair is, and which way it lies.
    long: np.ndarray
    lie: np.ndarray
    #: Which of `mats` each point is made of.
    what: np.ndarray
    mats: list[Mat]
    part: np.ndarray
    eyes: np.ndarray
    names: list[str]
    joints: np.ndarray
    weight: np.ndarray
    #: The bones a scene can move: a name, and which of the animal's own bones go with it.
    groups: list[tuple[str, str]] = field(default_factory=list)

    def pull(self, pattern: str) -> np.ndarray:
        """How much each point belongs to the animal's own bones with these names, from 0 to 1."""
        return self.weight[:, [i for i, n in enumerate(self.names) if re.search(pattern, n)]].sum(axis=1)

    def at(self, pattern: str) -> np.ndarray:
        """Where one of the animal's own bones begins."""
        return self.joints[next(i for i, n in enumerate(self.names) if re.search(pattern, n)), :3]

    def shift(self, by: Sequence[float]) -> "Pelt":
        """Moves the whole animal."""
        self.v = self.v + vec(by)
        self.joints[:, :3] += vec(by)
        self.eyes = self.eyes + np.array([*by, 0])
        return self

    def tint(self, where: np.ndarray, hex: str, amount: float = 1.0) -> "Pelt":
        """Paints over part of the coat. `where` runs from 0 to 1."""
        t = (np.clip(where, 0, 1) * amount)[:, None]
        self.rgb = self.rgb * (1 - t) + np.array(Mat(hex).rgb, dtype=F) * t
        return self

    def grade(self, gain: float | Sequence[float] = 1.0, gamma: float = 1.0) -> "Pelt":
        self.rgb = np.clip(np.clip(self.rgb, 0, 1) ** gamma * np.asarray(gain, dtype=F), 0, 1)
        return self

    def bare(self, where: np.ndarray, mat: Mat) -> "Pelt":
        """Skin, horn or claw instead of fur."""
        self.mats.append(mat)
        self.what[where] = len(self.mats) - 1
        self.long[where] = 0
        return self

    def bake(self, model: Model, order: dict[str, int]) -> Baked:
        count = len(self.v)
        w = np.zeros((count, len(self.groups)), dtype=F)
        left = np.ones(len(self.names), dtype=bool)
        for k, (_, pattern) in enumerate(self.groups):
            mine = np.array([bool(re.search(pattern, n)) for n in self.names]) & left
            left &= ~mine
            w[:, k] = self.weight[:, mine].sum(axis=1)
        w[:, 0] += self.weight[:, left].sum(axis=1)
        joints, weights = _strongest(w, np.array([order[g] for g, _ in self.groups]))
        codes = np.array([code(m) for m in self.mats], dtype=np.uint8)[self.what]
        surf = np.array([_surface(m) for m in self.mats], dtype=F)[self.what]
        way = self.lie - self.n * np.einsum("ij,ij->i", self.lie, self.n)[:, None]
        hair = np.zeros((count, 4), dtype=F)
        hair[:, :3] = way / (np.linalg.norm(way, axis=1, keepdims=True) + 1e-9)
        hair[:, 3] = np.clip(self.long / HAIR_MOST, 0, 1)
        rgb = np.clip(self.rgb, 0, 1).astype(F)
        zero = np.zeros(count, dtype=np.uint8)
        return Baked(
            self.v.astype(F), self.n.astype(F), self.f, np.hstack([rgb, np.ones((count, 1), dtype=F)]), np.hstack([rgb, np.zeros((count, 1), dtype=F)]),
            surf, joints, weights, np.stack([codes, codes, zero, zero], axis=1), hair, np.full(count, -1), self.v.astype(F).copy(),
        )


def pelt(m: Model, found: str, groups: Sequence[tuple[str, str]], coat: Mat, *, scale: float = 1.0, pivots: dict[str, str] | None = None) -> Pelt:
    """
    Brings a real animal into a model. `groups` names the bones of the model, each with a pattern for the animal's own bones
    that go with it; the first pattern that fits wins. A name with a dot, as in `head.jaw`, hangs from the one before the dot.
    """
    with np.load(FOUND / f"{found}.npz") as box:
        z = {k: box[k] for k in box.files}
    names = [str(n) for n in z["names"]]
    v, n = z["v"].astype(F) * scale, z["n"].astype(F) / 127
    weight = np.zeros((len(v), len(names)), dtype=F)
    np.put_along_axis(weight, z["pick"].astype(np.int64), z["top"].astype(F) / 255, axis=1)
    weight /= weight.sum(axis=1, keepdims=True) + 1e-9
    joints = z["joints"].astype(F)
    joints[:, :3] *= scale
    eyes = z["eyes"] * scale
    lie = weight @ joints[:, 3:]
    p = Pelt(found, v, n, z["f"].astype(np.int64), z["rgb"].astype(F) / 255, np.full(len(v), coat.hair, dtype=F), lie, np.zeros(len(v), dtype=np.int64), [coat], z["part"], eyes, names, joints, weight)
    for name, pattern in groups:
        parent, _, own = name.rpartition(".")
        own = own or name
        start = (pivots or {}).get(own, pattern)
        m.bone(own, p.at(start) if start else (0, 0.4 * scale, 0), parent or ("body" if own != "body" else "root"))
        p.groups.append((own, pattern or "$^"))
    m.pelts.append(p)
    return p


def look(m: Model, p: Pelt, *, iris: str, pupil: float = 24, ring: float = 60, size: float = 1.0, side: float = 40, up: float = 4, deep: float = 0.0, lid: Mat | None = None, rim: Mat = DARK_SKIN, looks: tuple[str, str] = ("open", "open"), bone: str = "head", white: str = "#1c120c", at: Sequence[Sequence[float]] | None = None, tag: str = "") -> None:
    """Living eyes, where the animal had its own. They face forwards, turned `side` degrees outwards."""
    lids: dict[str, list[float]] = m.traits.setdefault("lids", {})  # type: ignore[assignment]
    for (x, y, z, r), s, t in zip(p.eyes if at is None else at, (1, -1), "LR"):
        r = r * size
        a = np.radians(s * side)
        way = unit(vec((np.sin(a), np.tan(np.radians(up)), np.cos(a))))
        here = vec((x, y, z)) - way * deep * r
        frame = facing(way)
        eye = m.bone(f"eye{t}{tag}", here, bone)
        m.solid(eye, EYEBALL, _eyeball(r, iris, white, pupil, ring).moved(here, frame))
        m.solid(eye, GLINT, sphere((r * 0.13, r * 0.13, r * 0.05), 7).moved(here + frame @ vec((-0.32 * r, 0.42 * r, 0.86 * r)), frame))
        skin = replace(lid or rim, hair=0.0)
        top = m.bone(f"lid{t}{tag}", here, bone)
        tip = about((1, 0, 0), -40)
        m.solid(top, skin, _lid(r * 1.1).moved(here, frame @ tip))
        m.solid(top, rim, ring_(r * 1.075, r * 0.085, 20, 6).moved(here, frame @ tip))
        low = about((1, 0, 0), 227)
        m.solid(bone, skin, _lid(r * 1.07).moved(here, frame @ low))
        m.solid(bone, rim, ring_(r * 1.045, r * 0.075, 20, 6).moved(here, frame @ low))
        axis = frame[:, 0]
        lids[top] = [round(float(q), 4) for q in axis]
        for which, name in zip("ab", looks):
            down, slope = LIDS[name]
            if down or slope:
                m.pose(which, **{top: angles(about(way, s * slope) @ about(axis, down * 82))})
        # Hair does not grow over an eye.
        near = np.linalg.norm(p.v - here, axis=1)
        p.long *= np.clip((near - r * 1.25) / (r * 1.6), 0, 1)


def smooth(x: np.ndarray, low: float, high: float) -> np.ndarray:
    t = np.clip((x - low) / (high - low), 0, 1)
    return t * t * (3 - 2 * t)


__all__ = ["Pelt", "Solid", "look", "noise", "pelt", "smooth"]
