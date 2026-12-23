"""Sculpts the few things the film needs that are not in the books: python3 film/props.py

A clay alphabet, a hand to tap with, a tablet, rocket smoke, and two unwelcome guests: a billboard and a price tag.
"""
from __future__ import annotations

import json
import math
import string
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "studio"))
import bake  # noqa: E402
from clay import *  # noqa: E402,F403
from lettering import LILITA, Letters  # noqa: E402

OUT = HERE / "models"
GLYPHS = string.ascii_letters + string.digits + "!?.,$'-"
R = "root"
WHITE_CLAY = Mat("#ffffff", rough=0.24, fuzz=0.05)
MOUNT = Mat("#ffffff", rough=0.45, fuzz=0.15)


def glyph(job: tuple[str, bool]) -> tuple[str, float]:
    ch, rim = job
    letters = Letters(LILITA)
    m = Model(f"g-{ord(ch)}-{'mount' if rim else 'face'}", yaw=0)
    letters.lump(m.clay(k=0.004, detail=120, tris=3000 if rim else 6000, joint=0.01), ch, MOUNT if rim else WHITE_CLAY, rim, back=-0.11 if rim else 0.0)
    save(m)
    return ch, letters.width(ch)


def save(m: Model) -> None:
    (OUT / f"{m.name}.glb").write_bytes(bake.to_glb(m, bake.bake(m)))


def hand() -> Model:
    """A chubby white glove, pointing down. The tip of the finger is at the origin."""
    m = Model("hand", yaw=0)
    glove, sleeve, trim = Mat("#fffaf2", rough=0.55, fuzz=0.35), Mat("#ff6f4e", rough=0.6, fuzz=0.6), Mat("#ffd23f", rough=0.4, fuzz=0.2)
    c = m.clay(k=0.045, detail=120, tris=9000, joint=0.03)
    c.limb(R, (0, 0.075, 0), (0.0, 0.46, 0.0), 0.075, 0.09, glove)
    c.ball(R, (0.11, 0.68, 0.0), (0.225, 0.23, 0.14), glove)
    for i in range(3):
        x = 0.125 + 0.118 * i
        c.limb(R, (x, 0.56 + 0.012 * i, 0.03), (x, 0.44 + 0.03 * i, 0.13), 0.083 - 0.004 * i, 0.08 - 0.004 * i, glove, k=0.02)
        c.limb(R, (x, 0.44 + 0.03 * i, 0.13), (x, 0.56 + 0.02 * i, 0.19), 0.08 - 0.004 * i, 0.072 - 0.004 * i, glove, k=0.02)
    c.limb(R, (-0.06, 0.7, 0.05), (-0.13, 0.5, 0.15), 0.085, 0.074, glove, k=0.03)
    c.limb(R, (0.12, 0.84, 0), (0.12, 0.96, 0), 0.145, 0.14, glove)
    s = m.clay(k=0.02, detail=80, tris=2600, joint=0.03)
    s.disc(R, (0.12, 1.0, 0), 0.19, 0.055, 0.05, trim)
    s.limb(R, (0.12, 1.12, 0), (0.14, 2.2, 0), 0.185, 0.25, sleeve)
    return m


def tablet() -> Model:
    """A tablet in a thick bumper that a toddler can drop. It lies on its back, one unit and a bit across."""
    m = Model("tablet", yaw=0)
    bumper, dark = Mat("#ff6f4e", rough=0.5, fuzz=0.3), Mat("#1d1a26", rough=0.18, fuzz=0)
    c = m.clay(k=0.05, detail=150, tris=12000, joint=0.02)
    c.box(R, (0, 0, 0), (0.86, 0.062, 0.53), 0.058, bumper)
    for x in (-1, 1):
        for z in (-1, 1):
            c.ball(R, (x * 0.8, 0, z * 0.47), (0.125, 0.092, 0.125), bumper)
    c.cut(lambda p: d_box(p, (0, 0.09, 0), (0.765, 0.05, 0.44), 0.02), 0.012)
    m.solid(R, dark, block((0.775, 0.012, 0.45), 0.008).moved((0, 0.036, 0)))
    return m


def puff(n: int) -> Model:
    """A lump of rocket smoke, about one unit across, that looks right from every side."""
    m = Model(f"puff-{n}", yaw=0)
    dice = np.random.default_rng(40 + n)
    c = m.clay(k=0.085, detail=96, tris=3600, joint=0.02)
    soft = Mat("#f7f2f8", rough=0.95, fuzz=1)
    c.ball(R, (0, 0, 0), 0.3, soft)
    for i in range(11):
        # Evenly round a ball, then nudged, so that no two lumps match.
        y = 1 - (i + 0.5) * 2 / 11
        a = i * 2.39996 + n
        out = np.array([math.cos(a) * math.sqrt(1 - y * y), y, math.sin(a) * math.sqrt(1 - y * y)]) + dice.normal(0, 0.12, 3)
        size = 0.15 + 0.12 * dice.random()
        c.ball(R, tuple(out / np.linalg.norm(out) * (0.47 - size * 0.62)), size, soft)
    return m


def jet() -> Model:
    """What comes out of a rocket, one unit long: nearly white at the top, then yellow, then orange."""
    m = Model("jet", yaw=0)
    orange, yellow, white = (Mat(c, rough=0.5, glow=0.95, fuzz=0) for c in ("#ff6a1f", "#ffc52e", "#fff3b0"))
    c = m.clay(k=0.05, detail=120, tris=5000, joint=0.02)
    c.ball(R, (0, -0.12, 0), (0.24, 0.2, 0.24), orange)
    c.limb(R, (0, -0.15, 0), (0, -1.0, 0), 0.2, 0.012, orange)
    for i in range(6):
        a = i * math.pi / 3
        x, z = math.cos(a), math.sin(a)
        c.limb(R, (x * 0.1, -0.2, z * 0.1), (x * 0.2, -0.56 - 0.1 * (i % 2), z * 0.2), 0.1, 0.012, orange)
    edge = lambda p, at: at - p[:, 1] + 0.05 * np.sin(np.arctan2(p[:, 2], p[:, 0]) * 6)  # noqa: E731
    c.patch(lambda p: edge(p, -0.42), yellow)
    c.patch(lambda p: edge(p, -0.17), white)
    return m


def billboard() -> Model:
    m = Model("billboard", yaw=0)
    grey, pale, post = Mat("#6d7280", rough=0.7, fuzz=0.2), Mat("#d5d8df", rough=0.6, fuzz=0.1), Mat("#50545f", rough=0.7)
    c = m.clay(k=0.02, detail=110, tris=5000, joint=0.02)
    c.box(R, (0, 0.98, 0), (0.78, 0.5, 0.07), 0.06, grey)
    c.patch(lambda p: np.maximum(d_box(p, (0, 0.98, 0.07), (0.68, 0.4, 0.2), 0.05), -p[:, 2]), pale)
    for x in (-0.45, 0.45):
        c.limb(R, (x, 0.04, 0), (x, 0.55, 0), 0.055, 0.05, post)
    return m


def pricetag() -> Model:
    m = Model("pricetag", yaw=0)
    c = m.clay(k=0.02, detail=110, tris=5000, joint=0.02)
    shape = np.array([(-0.5, -0.36), (0.3, -0.36), (0.62, 0), (0.3, 0.36), (-0.5, 0.36)], dtype=float)
    c.slab(R, (0, 0.4, 0), shape, 0.07, Mat("#aab0bd", rough=0.5, fuzz=0.2), soft=0.05)
    c.cut(lambda p: d_disc(p, (0.4, 0.4, 0), 0.07, 0.3, 0.01, (90, 0, 0)), 0.02)
    return m


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    with ProcessPoolExecutor(4) as pool:
        widths = dict(pool.map(glyph, [(ch, rim) for ch in GLYPHS for rim in (False, True)]))
    (OUT / "widths.json").write_text(json.dumps(widths))
    for make in (hand, tablet, billboard, pricetag, jet):
        save(make())
    for n in range(3):
        save(puff(n))
    print(len(widths), "letters and eight props")
