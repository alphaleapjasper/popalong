"""Real things, modelled by other people from life. `studio/find.py` took them apart; here they get their paint and their joints."""
from __future__ import annotations

from pathlib import Path
from typing import Iterator

import numpy as np

from clay import Mat, Model, Solid
from workshop import toy

FOUND = Path(__file__).resolve().parents[1] / "found"
#: Paint so smooth that the street is reflected in it, and window glass.
gloss = lambda hex, rough=0.16, metal=0.0, glow=0.0: Mat(hex, rough=rough, metal=metal, glow=glow, fuzz=0, stuff="gloss")  # noqa: E731
CHROME = gloss("#d0d2d4", 0.2, 0.96)
PANE = Mat("#0c1210", rough=0.04, fuzz=0, stuff="glass")
RUBBER = Mat("#1b1a19", rough=0.86, fuzz=0, stuff="asphalt")


def _parts(name: str) -> Iterator[tuple[str, str, np.ndarray, np.ndarray, np.ndarray]]:
    with np.load(FOUND / f"{name}.npz") as box:
        for key in [k[:-4] for k in box.files if k.endswith("name")]:
            part, stuff = box[f"{key}name"]
            yield str(part), str(stuff), box[f"{key}v"], box[f"{key}n"], box[f"{key}f"].astype(np.int64)


@toy
def bus() -> Model:
    """An AEC Regent III, after the model by ReneKoh."""
    m = Model("bus", yaw=83)
    m.traits["drives"] = 1
    s = 0.9 / 4.27
    axles = {"0": 3.418, "1": -1.742}
    m.traits["axles"], m.traits["wheel"] = round((axles["0"] - axles["1"]) * s, 3), round(0.525 * s, 3)
    body = m.bone("body", (0, 0.55 * s, 0))
    shell = m.bone("torso", (0, 0.62 * s, 0.2 * s), body)
    for i, z in axles.items():
        for side, t in ((1, "L"), (-1, "R")):
            m.bone(f"wheel{i}{t}", (side * 0.95 * s, 0.545 * s, z * s), body)
    red = gloss("#960f0b", 0.24)
    paints = {
        "aiStandardSurface4": red, "chrome": CHROME, "chrome_reflector": CHROME, "ai_all": CHROME, "aiStandardSurface16": CHROME, "glass45": PANE, "headlights": PANE,
        "orange_plastic": gloss("#d8701a", 0.2), "orangey_back": gloss("#c8501a", 0.2), "plastic": Mat("#161616", 0.42, fuzz=0), "rubber1": RUBBER, "seats2": Mat("#6e1814", 0.8, fuzz=0.6, stuff="cloth"),
        "sign": Mat("#0b0b0b", 0.6, fuzz=0), "signtext": gloss("#0a0a0a", 0.3), "words": Mat("#f4ecd0", 0.7, fuzz=0, stuff="gloss"), "some_parts2": Mat("#1c1412", 0.5, fuzz=0), "aiStandardSurface3": Mat("#b8a888", 0.4, fuzz=0),
        "aiStandardSurface5": Mat("#3a3a3a", 0.6, fuzz=0, stuff="metal"), "bulb": gloss("#fff6dc", 0.3), "lambert1": gloss("#d86a20", 0.3), "wiper": Mat("#141414", 0.4, fuzz=0),
    }
    for part, stuff, v, n, f in _parts("bus-regent"):
        mat = paints[stuff.replace("aec_regent_iii_new", "")]
        middle, size = (v.min(0) + v.max(0)) / 2, v.max(0) - v.min(0)
        bone = shell
        for i, z in axles.items():
            if abs(middle[0]) > 0.5 and np.hypot(middle[1] - 0.545, middle[2] - z) < 0.54 and size.max() < 1.12 and "mudguard" not in part:
                bone = f"wheel{i}{'L' if middle[0] > 0 else 'R'}"
        if bone != shell and mat is red:
            mat = gloss("#6e0c0a", 0.3)
        m.solid(bone, mat, Solid(v * s, n, f))
    return m
