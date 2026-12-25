"""How a real animal holds itself. Its skin is taken standing on its own four feet, because that is how it gets about. Sitting,
lying down and looking up are stances: turns of the bones that it can get up from, and go back to."""
from __future__ import annotations

import re
from functools import cache

import numpy as np

from anatomy import angles
from beasts import BEASTS, Beast
from clay import Mat, Model, turn
from pelt import pelt


def _about(axis: int, degrees: float) -> np.ndarray:
    r = [0.0, 0.0, 0.0]
    r[axis] = degrees
    return turn(r).astype(np.float64)


def _carried(beast: Beast, names: list[str], above: np.ndarray) -> np.ndarray:
    """Which way each of the animal's own bones is turned by this pose, the way studio/tame.py would turn it."""
    kids: dict[int, list[int]] = {}
    for i, up in enumerate(above):
        kids.setdefault(int(up), []).append(i)
    turned = np.tile(_about(0, beast.tip), (len(names), 1, 1))
    for pattern, (x, y, z) in beast.pose:
        first = next((i for i, n in enumerate(names) if re.fullmatch(pattern + r"(_\d+)?", n)), None)
        if first is None:
            raise KeyError(f"There is no bone called {pattern}.")
        q = _about(2, z) @ _about(1, y) @ _about(0, x)
        todo = [first]
        while todo:
            i = todo.pop()
            turned[i] = q @ turned[i]
            todo += kids.get(i, [])
    return turned


def _middle(turns: np.ndarray, weight: np.ndarray) -> np.ndarray:
    """The turn in the middle of several."""
    u, _, vt = np.linalg.svd(np.einsum("i,ijk->jk", weight, turns))
    return u @ np.diag([1, 1, np.sign(np.linalg.det(u @ vt))]) @ vt


def hold(m: Model, stance: str, skin: str) -> Model:
    """From now on the animal rests in this stance, one of the poses in studio/beasts.py. Its `skin` was taken in another."""
    if stance != skin:
        m.stance = (stance, skin)  # type: ignore[attr-defined]
    return m


class Posture:
    """An animal in its stance, as tall, as wide and in the same place as it will be when it rests: for whatever is made to go with it."""

    def __init__(self, p, stance: str, skin: str) -> None:
        there, here = (_carried(BEASTS[name], p.names, p.above) for name in (stance, skin))
        self.p, self.turned = p, np.einsum("nij,nkj->nik", there, here)
        self.old, self.new = p.joints[:, :3].astype(np.float64), np.zeros((len(p.names), 3))
        for i, up in enumerate(p.above):
            self.new[i] = self.old[i] if up < 0 else self.turned[up] @ (self.old[i] - self.old[up]) + self.new[up]
        moved = np.einsum("nij,vnj->vni", self.turned, p.v[:, None] - self.old[None]) + self.new[None]
        self.v = np.einsum("vn,vni->vi", p.weight, moved)
        self.n = np.einsum("vn,nij,vj->vi", p.weight, self.turned, p.n)
        body = self.v[p.pull("[Tt]ail|Rabo") < 0.2]
        shift = np.array([-np.median(body[:, 0]), -body[:, 1].min(), -np.percentile(body[:, 2], (4, 96)).mean()])
        self.v += shift
        self.new += shift

    def back(self, bone: str, points) -> np.ndarray:
        """Where something has to be on the standing animal, to be at these points when it rests. It goes along with this bone of its own."""
        i = next(i for i, n in enumerate(self.p.names) if re.search(bone, n))
        return ((np.asarray(points, dtype=np.float64) - self.new[i]) @ self.turned[i] + self.old[i]).astype(np.float32)


@cache
def fitting(stance: str, skin: str) -> float:
    """How large its skin has to be drawn for the animal to be one unit tall when it rests."""
    if stance == skin:
        return 1.0
    return 1 / float(Posture(pelt(Model("rest"), skin, [("body", "")], Mat("#ffffff")), stance, skin).v[:, 1].max())


def settle(m: Model, mesh, posed) -> None:
    """Works a stance into the poses of a finished model, and writes down which way it turns each bone, for the app to undo when it gets up."""
    stance, skin = getattr(m, "stance", (None, None))
    if not stance:
        return
    p = m.pelts[0]
    there, here = (_carried(BEASTS[name], p.names, p.above) for name in (stance, skin))
    turned = np.einsum("nij,nkj->nik", there, here)
    much = p.weight.sum(axis=0) + 1e-6
    left = np.ones(len(p.names), dtype=bool)
    held: dict[str, np.ndarray] = {"root": np.eye(3)}
    for bone, pattern in p.groups:
        mine = np.array([bool(re.search(pattern, n)) for n in p.names]) & left
        left &= ~mine
        if mine.any():
            held[bone] = _middle(turned[mine], much[mine])
    held["body"] = np.eye(3)
    if "ribs" in held:
        held["torso"] = held["ribs"]

    def over(bone: str) -> np.ndarray:
        up = m.bones[bone].parent
        while up not in held:
            up = m.bones[up].parent
        return held[up]

    wanted = {which: {b: dict(v) for b, v in pose.items()} for which, pose in m.poses.items()}
    # First with nothing but the stance, to see where that leaves its feet.
    m.poses["a"] = {b: {"r": angles(over(b).T @ s)} for b, s in held.items() if b != "root"}
    v, _, _ = posed(m, mesh, "a")
    body = v[: len(p.v)][p.pull("[Tt]ail|Rabo") < 0.2]  # Not what it holds, or what lies over it.
    shift = np.array([-np.median(body[:, 0]), -body[:, 1].min(), -np.percentile(body[:, 2], (4, 96)).mean()])
    for which, pose in wanted.items():
        out = {b: e for b, e in pose.items() if b not in held}
        for b, s in held.items():
            if b == "root":
                continue
            e = pose.get(b, {})
            up = over(b).T
            entry = {"r": angles(up @ turn(e.get("r", (0, 0, 0))) @ s)}
            t = up @ np.array(e.get("t", (0, 0, 0)), dtype=float) + (shift if b == "body" else 0)
            if np.abs(t).max() > 1e-5:
                entry["t"] = [float(q) for q in t]
            if "s" in e:
                entry["s"] = e["s"]
            if np.abs(entry["r"]).max() > 0.01 or len(entry) > 1:
                out[b] = {k: [float(q) for q in x] for k, x in entry.items()}
        m.poses[which] = out
    m.traits["stance"] = {"turn": {b: [round(float(q), 3) for q in angles(s)] for b, s in held.items() if b != "root"}, "shift": [round(float(q), 4) for q in shift]}
