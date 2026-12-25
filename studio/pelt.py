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
    #: What each part of a machine was made of, by the name its maker gave it.
    stuff: list[str] = field(default_factory=list)
    #: Which bone each of its own bones hangs from, or -1.
    above: np.ndarray = field(default_factory=lambda: np.zeros(0, dtype=int))
    #: How each of its own bones has been turned since its skin was taken.
    spun: np.ndarray | None = None
    #: Which way the head is turned: its own left, up and forwards.
    face: np.ndarray = field(default_factory=lambda: np.eye(3, dtype=F))

    def turned(self, back: str, nose: np.ndarray | None = None, on: str = "head") -> np.ndarray:
        """Works out which way the head is turned, from its eyes and its nose, and returns every point as seen from between the eyes, in eye widths."""
        left, right = self.eyes[0, :3], self.eyes[1, :3]
        middle, wide = (left + right) / 2, np.linalg.norm(left - right)
        x = unit(left - right)
        rough = unit((nose if nose is not None else self.nose(on)) - self.at(back))
        y = unit(np.cross(rough, x))
        self.face = np.stack([x, y, np.cross(x, y)], axis=1).astype(F)
        return (self.v - middle) @ self.face / wide

    def nose(self, on: str) -> np.ndarray:
        """The foremost point of its head."""
        mine = self.v[self.pull(on) > 0.5]
        return mine[mine[:, 2].argmax()]

    def along(self, bones: Sequence[str]) -> np.ndarray:
        """How far along a chain of its bones each point is, from 0 at the first to 1 at the last."""
        w = np.stack([self.pull(b) for b in bones], axis=1)
        return w @ np.linspace(0, 1, len(bones)) / np.maximum(w.sum(axis=1), 1e-6)

    def seat(self, out: float = 0.5) -> "Pelt":
        """Puts the eyes back on the face after it has been reshaped, with this much of each showing."""
        for e in self.eyes:
            d = (self.v - e[:3]) @ self.face
            here = d[(np.hypot(d[:, 0], d[:, 1]) < e[3] * 1.05) & (np.abs(d[:, 2]) < e[3] * 5)]
            if len(here):
                e[:3] += self.face[:, 2] * (np.percentile(here[:, 2], 70) - e[3] * (1 - out))
        return self

    def thin(self, pattern: str, size: float) -> "Pelt":
        """Makes a limb or a tail thicker or thinner, round its own bones."""
        for i, n in enumerate(self.names):
            if re.search(pattern, n):
                a, d = self.joints[i, :3], self.joints[i, 3:]
                out = self.v - a
                out = out - (out @ d)[:, None] * d
                self.v = self.v - out * (1 - size) * self.weight[:, i : i + 1]
        return self

    def shape(self, where: np.ndarray, at: Sequence[float], size: Sequence[float], frame: np.ndarray | None = None) -> "Pelt":
        """Makes part of it bigger or smaller about a point: its own left, up and forwards if it is given the `frame` of the head."""
        q = np.eye(3) if frame is None else frame
        d = (self.v - vec(at)) @ q
        self.v = self.v + (np.clip(where, 0, 1)[:, None] * (d * (vec(size) - 1)) @ q.T).astype(F)
        return self

    def made(self, pattern: str) -> np.ndarray:
        """Which points belong to parts whose maker called their material this."""
        return np.isin(self.part, [i for i, n in enumerate(self.stuff) if re.search(pattern, n)])

    def calm(self, where: np.ndarray, times: int = 3) -> np.ndarray:
        """The same patch without specks and ragged edges: every point goes along with most of its neighbours."""
        key = np.unique(np.round(self.v, 4), axis=0, return_inverse=True)[1].ravel()
        count = key.max() + 1
        share = np.bincount(key, where.astype(F), count) / np.bincount(key, minlength=count)
        a = np.concatenate([self.f[:, [0, 1]], self.f[:, [1, 2]], self.f[:, [2, 0]]])
        i, j = key[a[:, 0]], key[a[:, 1]]
        near = np.maximum(np.bincount(i, minlength=count), 1)
        for _ in range(times):
            share = (np.bincount(i, share[j], count) / near + share) / 2
        return share[key] > 0.5

    def pull(self, pattern: str) -> np.ndarray:
        """How much each point belongs to the animal's own bones with these names, from 0 to 1."""
        return self.weight[:, [i for i, n in enumerate(self.names) if re.search(pattern, n)]].sum(axis=1)

    def at(self, pattern: str) -> np.ndarray:
        """Where one of the animal's own bones begins."""
        return self.joints[next(i for i, n in enumerate(self.names) if re.search(pattern, n)), :3]

    def settle(self, turns: dict[str, np.ndarray], shifts: dict[str, Sequence[float]] | None = None) -> "Pelt":
        """Moves its own skeleton, every bone about its own joint and with all that hang from it. The skin follows, and this is how it stands from now on."""
        n = len(self.names)
        turn_, move = np.tile(np.eye(3), (n, 1, 1)), np.zeros((n, 3))
        for what, into in ((turns, turn_), (shifts or {}, move)):
            for pattern, much in what.items():
                hits = [i for i, name in enumerate(self.names) if re.search(pattern, name)]
                if not hits:
                    raise KeyError(f"{self.name} has no bone like {pattern}")
                for i in hits:
                    into[i] = much
        done_r, done_t = np.zeros((n, 3, 3)), np.zeros((n, 3))
        known: set[int] = set()

        def solve(i: int) -> None:
            if i in known:
                return
            j, up = self.joints[i, :3], int(self.above[i])
            r, t = turn_[i], j - turn_[i] @ j + move[i]
            if up >= 0:
                solve(up)
                r, t = done_r[up] @ r, done_r[up] @ t + done_t[up]
            done_r[i], done_t[i] = r, t
            known.add(i)

        for i in range(n):
            solve(i)
        self.spun = done_r if self.spun is None else done_r @ self.spun
        r, t = np.einsum("vb,bij->vij", self.weight, done_r), self.weight @ done_t
        self.v = (np.einsum("vij,vj->vi", r, self.v) + t).astype(F)
        self.n = unit(np.einsum("vij,vj->vi", r, self.n)).astype(F)
        self.lie = np.einsum("vij,vj->vi", r, self.lie).astype(F)
        head = next((i for i, name in enumerate(self.names) if re.search("[Hh]ead", name)), 0)
        self.eyes = self.eyes.copy()
        self.eyes[:, :3] = self.eyes[:, :3] @ done_r[head].T + done_t[head]
        self.face = (done_r[head] @ self.face).astype(F)
        self.joints = np.hstack([np.einsum("bij,bj->bi", done_r, self.joints[:, :3]) + done_t, np.einsum("bij,bj->bi", done_r, self.joints[:, 3:])]).astype(F)
        return self

    def belong(self, name: str, where: np.ndarray) -> "Pelt":
        """Makes these points part of one of the stiff bones."""
        self.weight[where] = 0
        self.weight[where, self.names.index(name)] = 1
        return self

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
        w[:, 0] += np.clip(1 - w.sum(axis=1), 0, 1)  # What follows no bone at all stays with the body.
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


def pelt(m: Model, found: str, groups: Sequence[tuple[str, str]], coat: Mat, *, scale: float = 1.0, pivots: dict[str, str] | None = None, bones: dict[str, Sequence[float]] | None = None) -> Pelt:
    """
    Brings a real animal into a model. `groups` names the bones of the model, each with a pattern for the animal's own bones
    that go with it; the first pattern that fits wins. A name with a dot, as in `head.jaw`, hangs from the one before the dot.
    Something without a skeleton is given stiff `bones` here, by name and place, and `Pelt.belong` says what is part of each.
    """
    with np.load(FOUND / f"{found}.npz") as box:
        z = {k: box[k] for k in box.files}
    names = [str(n) for n in z["names"]]
    v, n = z["v"].astype(F) * scale, z["n"].astype(F) / 127
    weight = np.zeros((len(v), max(1, len(names))), dtype=F)
    if names:
        np.put_along_axis(weight, z["pick"].astype(np.int64), z["top"].astype(F) / 255, axis=1)
    joints = z["joints"].astype(F)
    if bones:
        names = list(bones)
        joints = np.array([[*at, 0, 0, -1] for at in bones.values()], dtype=F)
        weight = np.zeros((len(v), len(names)), dtype=F)
        weight[:, 0] = 1
    weight /= weight.sum(axis=1, keepdims=True) + 1e-9
    joints[:, :3] *= scale
    eyes = z["eyes"] * scale
    lie = weight @ joints[:, 3:]
    p = Pelt(found, v, n, z["f"].astype(np.int64), z["rgb"].astype(F) / 255, np.full(len(v), coat.hair, dtype=F), lie, np.zeros(len(v), dtype=np.int64), [coat], z["part"], eyes, names, joints, weight)
    p.above = z["above"].astype(int) if "above" in z else p.above
    p.stuff = [str(q) for q in z["stuff"]] if "stuff" in z else []
    for name, pattern in groups:
        parent, _, own = name.rpartition(".")
        own = own or name
        start = (pivots or {}).get(own, pattern)
        m.bone(own, p.at(start) if start else (0, 0.4 * scale, 0), parent or ("body" if own != "body" else "root"))
        p.groups.append((own, pattern or "$^"))
    m.pelts.append(p)
    m.traits["real"] = 1
    return p


def look(m: Model, p: Pelt, *, iris: str, pupil: float = 24, ring: float = 60, size: float = 1.0, side: float = 40, up: float = 4, deep: float = 0.0, lid: Mat | None = None, rim: Mat = DARK_SKIN, looks: tuple[str, str] = ("open", "open"), bone: str = "head", white: str = "#1c120c", at: Sequence[Sequence[float]] | None = None, tag: str = "", socket: bool = False, ways: Sequence[Sequence[float]] | None = None) -> None:
    """Living eyes, where the animal had its own. They face the way the head does, turned `side` degrees outwards. An animal with real eyelids has a `socket`."""
    lids: dict[str, list[float]] = m.traits.setdefault("lids", {})  # type: ignore[assignment]
    for i, ((x, y, z, r), s, t) in enumerate(zip(p.eyes if at is None else at, (1, -1), "LR")):
        r = r * size
        a = np.radians(s * side)
        way = unit(p.face @ unit(vec((np.sin(a), np.tan(np.radians(up)), np.cos(a)))))
        here = vec((x, y, z)) - way * deep * r
        way = way if ways is None else unit(vec(ways[i]))
        here = here if ways is None else vec((x, y, z)) - way * deep * r
        frame = facing(way)
        eye = m.bone(f"eye{t}{tag}", here, bone)
        m.solid(eye, EYEBALL, _eyeball(r, iris, white, pupil, ring).moved(here, frame))
        m.solid(eye, GLINT, sphere((r * 0.13, r * 0.13, r * 0.05), 7).moved(here + frame @ vec((-0.32 * r, 0.42 * r, 0.86 * r)), frame))
        skin = replace(lid or rim, hair=0.0)
        top = m.bone(f"lid{t}{tag}", here, bone)
        tip = about((1, 0, 0), -40)
        if socket:  # Its lid waits inside, behind the real one.
            tip = about((1, 0, 0), -52)
            m.solid(top, skin, _lid(r * 1.03).moved(here, frame @ tip))
            m.solid(top, rim, ring_(r * 1.02, r * 0.05, 20, 6).moved(here, frame @ tip))
        else:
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
        p.long *= np.clip((near - r * (0.9 if socket else 1.25)) / (r * 1.6), 0, 1)


def smooth(x: np.ndarray, low: float, high: float) -> np.ndarray:
    t = np.clip((x - low) / (high - low), 0, 1)
    return t * t * (3 - 2 * t)


__all__ = ["Pelt", "Solid", "look", "noise", "pelt", "smooth"]
