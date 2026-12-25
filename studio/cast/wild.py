"""Wild animals, small ones and the ones in the sea, after scans of real ones. `studio/tame.py` brings them in."""
from __future__ import annotations

import math

import frames
from clay import noise
from growth import leafy, leaves
from kinds import *  # noqa: F403
from pelt import Pelt, look, pelt, smooth
from stance import Posture
from workshop import toy

LR = ((1, "L"), (-1, "R"))
DAMP = Mat("#ffffff", rough=0.24, fuzz=0, stuff="skin")
SLICK = Mat("#ffffff", rough=0.2, fuzz=0, stuff="plain")


# --- frogs ---------------------------------------------------------------------------------------


def _frog(name: str, looks: tuple[str, str], yaw: float, gain: tuple[float, float, float]) -> tuple[Model, Pelt]:
    """A Japanese tree frog, scanned from life by ffishAsia and floraZia."""
    m = Model(name, yaw=yaw)
    p = pelt(m, "frog", frames.FROG.groups, DAMP, pivots=frames.FROG.pivots)
    m.traits |= {"quad": 1, "habit": "frog"}
    p.grade(gain, 1.0)
    look(m, p, iris="#b08c34", white="#3c2c14", pupil=34, ring=72, size=1.02, deep=0.12, lid=Mat("#5c7024", rough=0.3, fuzz=0, stuff="skin"), rim=Mat("#2c2010", rough=0.3, fuzz=0), ways=[(0.85, 0.12, 0.5), (-0.85, 0.12, 0.5)], looks=looks)
    return m, p


@toy
def frog_green() -> Model:
    m, _ = _frog("frog-green", ("open", "wide"), 40, (1.0, 1.32, 0.86))
    m.pose("b", body=(-9, 0, 0), head=(-8, 0, 0), jaw=(16, 0, 0))
    return m


@toy
def frog_sleepy() -> Model:
    from growth import bloom, petal

    m, _ = _frog("frog-sleepy", ("soft", "shut"), 34, (0.95, 1.2, 0.85))
    a = np.linspace(0.5, 2 * np.pi + 0.14, 60)
    rows = [np.stack([np.sin(a) * 1.05 * k, 0.01 + 0.05 * k**7 + 0.006 * np.sin(a * 6) * k, -0.05 + np.cos(a) * 1.05 * k], axis=1) for k in np.linspace(0, 1, 9)]
    v = np.concatenate(rows).astype(F)
    f = [q for i in range(8) for j in range(59) for q in ((i * 60 + j, (i + 1) * 60 + j, i * 60 + j + 1), (i * 60 + j + 1, (i + 1) * 60 + j, (i + 1) * 60 + j + 1))]
    vein = 0.84 + 0.32 * np.clip(np.cos(np.tile(a, 9) * 16), 0, 1) ** 8
    m.solid("root", Mat("#486c34", rough=0.26, fuzz=0, stuff="leaf"), Solid(v, np.tile(UP, (len(v), 1)).astype(F), np.asarray(f), np.tile(vein[:, None], (1, 3)).astype(F)))
    lily = m.bone("lily", (0.98, 0.05, 0.5))
    bloom(m, (0.98, 0.06, 0.5), (0, 1, 0.15), 10, 0.32, 0.95, 0.2, petal("#eec4d0"), 2, rows=3, bone=lily)
    m.solid(lily, Mat("#dca82c", rough=0.9, fuzz=0, stuff="moss"), sphere((0.06, 0.052, 0.06), 12).moved((0.98, 0.13, 0.5)))
    m.pose("a", body=dict(t=(0, 0.03, 0)))
    m.pose("b", body=dict(t=(0, -0.05, 0)), head=(8, 0, 4))
    return m


# --- the bee -------------------------------------------------------------------------------------


@toy
def bee() -> Model:
    """After the scan of a real carpenter bee by ffishAsia and floraZia. Honey bees have stripes, and wings that can be seen through."""
    from fable import _membrane

    m = Model("bee", yaw=48)
    p = pelt(m, "bee", [("body", ""), ("torso", "hips"), ("head", "head")], Mat("#ffffff", rough=0.42, fuzz=0.2, stuff="fur"))
    x, y, z = p.v.T
    wings = ((y > 0.66) & (np.abs(x) > 0.2) & (z < 0.26)) | ((y > 0.79) & (z < 0.12))
    p.f = p.f[~wings[p.f].any(axis=1)]
    light = p.rgb @ vec((0.35, 0.4, 0.25))
    fluff = (p.rgb[:, 0] > p.rgb[:, 2] * 1.6) & (light > 0.2) & (y > 0.4) & (z > -0.02) & (z < 0.42)
    fluff = p.calm(fluff, 3)
    p.long = np.where(fluff, 0.045, 0.008)
    p.tint(fluff * 1.0, "#c8963c", 0.35)
    tail_ = (z < -0.02) & (y > 0.36) & (np.abs(x) < 0.27)
    band = tail_ * smooth(np.sin((z + 0.04 + 0.12 * (y - 0.6)) * 52), -0.1, 0.35)
    p.tint(band, "#c07c1c", 0.9)
    p.long = np.where(tail_ & (band > 0.5), 0.02, p.long)
    p.bare(p.calm((z > 0.36) & (light < 0.2)), Mat("#ffffff", rough=0.2, fuzz=0, stuff="scales"))
    for s, t in LR:
        w = m.bone(f"wing{t}", (s * 0.15, 0.7, 0.12), "body")
        _membrane(m, w, (s * 0.15, 0.7, 0.12), s, 0.66, 0.2, -0.75, 0.5)
        _membrane(m, w, (s * 0.15, 0.68, 0.04), s, 0.44, 0.16, -1.0, 0.3)
    m.pose("b", body=(-10, 0, 8))
    m.traits["flutters"] = 26
    return m


# --- the elephant --------------------------------------------------------------------------------


@toy
def elephant_happy() -> Model:
    """After the scan of a real one, "Elephant in the Rotunda", by agancz."""
    m = Model("elephant-happy", yaw=44)
    p = pelt(m, "elephant", frames.ELEPHANT.groups, Mat("#ffffff", rough=0.86, fuzz=0.1, stuff="skin"), pivots=frames.ELEPHANT.pivots)
    m.traits |= {"quad": 1, "habit": "elephant"}
    toes = np.array([p.v[(p.pull(q) > 0.5) & (p.v[:, 1] < 0.12)][:, [0, 2]].mean(axis=0) for q in ("armL", "armR", "legL", "legR")])
    crumbs = (p.v[:, 1] < 0.05) & (np.min([np.hypot(p.v[:, 0] - a, p.v[:, 2] - b) for a, b in toes], axis=0) > 0.095)
    p.f = p.f[~crumbs[p.f].any(axis=1)]  # What was left of the floor of the museum.
    ears = p.pull("ear") > 0.25
    seen = p.rgb @ vec((0.35, 0.4, 0.25))
    seen = np.where(ears, np.minimum(seen, 0.36 + 0.1 * noise(p.v, 14, 6)), seen)  # The lamps of the museum shine through their ragged edges.
    light = seen[:, None].astype(F)
    tusks = p.calm(~ears & (p.rgb[:, 0] > 0.55) & (p.v[:, 2] > 0.46) & (p.v[:, 1] < 0.7) & (p.pull("head|trunk") > 0.4), 2)
    grey = np.array(Mat("#8c8078").rgb) * (0.32 + 1.55 * light) / 0.98
    p.rgb = np.where(tusks[:, None], p.rgb, np.where(ears[:, None], grey, grey * 0.8 + p.rgb * 0.2)).astype(F)
    p.tint(tusks * 1.0, "#e8dcc0", 0.5).bare(tusks, Mat("#ffffff", rough=0.34, fuzz=0, stuff="plain"))
    skin_ = hide("#6c625c", 0.7)
    eyes_ = [p.v[np.argmin(np.linalg.norm(p.v - vec(q), axis=1))] for q in ((0.13, 0.76, 0.5), (-0.09, 0.76, 0.5))]
    look(m, p, iris="#6c4420", white="#2c1c14", pupil=36, ring=74, lid=skin_, rim=hide("#3c3430", 0.6), at=[(*q, 0.016) for q in eyes_], ways=[(1, 0.02, 0.35), (-1, 0.02, 0.35)], looks=("open", "soft"), deep=0.1)
    m.pose("b", neck=(-8, 0, 0), head=(-6, 0, 5), trunk1=(-14, 0, 0), trunk2=(-24, 0, 0), earL=(0, -34, 8), earR=(0, 34, -8), tail1=(0, 24, 0))
    return m


# --- the sea -------------------------------------------------------------------------------------


@toy
def whale() -> Model:
    """A southern right whale, after the one by the Digital Life Project."""
    m = Model("whale", yaw=58)
    groups = [
        ("body", ""), ("torso", r"Master|V1|Head\.0(11|07|15|05|13)_"), ("head", r"Head_R|Jaw|Nostril"), ("armL", r"Head\.0(27|30|29|31)_"), ("armR", r"Head\.0(28|33|32|34)_"),
        ("tail1", r"Head\.0(09|17)_"), ("tail1.tail2", r"Head\.0(04|12)_"), ("tail2.tail3", r"Head\.0(08|16)_"), ("tail3.tail4", r"Head\.0(06|14)_"), ("tail4.tail5", r"Head\.0(10|18|19|20|21|22|23|24)_"),
    ]
    p = pelt(m, "whale", groups, Mat("#ffffff", rough=0.22, fuzz=0, stuff="skin"), pivots={"head": "Head_R", "torso": "Master", "armL": r"Head\.027", "armR": r"Head\.028", "tail1": r"Head\.009", "tail2": r"Head\.004", "tail3": r"Head\.008", "tail4": r"Head\.006", "tail5": r"Head\.010"})
    m.traits["quad"] = m.traits["vast"] = 1
    pale = p.rgb.min(axis=1) > 0.4
    p.rgb = np.where(pale[:, None], p.rgb * 0.95, p.rgb * vec((0.9, 1.05, 1.22)) * (0.9 + 0.3 * noise(p.v, 5, 3))[:, None]).astype(F)
    p.bare(pale, Mat("#ffffff", rough=0.8, fuzz=0, stuff="plaster"))
    look(m, p, iris="#4c3820", white="#1c1614", pupil=34, ring=72, size=0.9, deep=0.1, lid=Mat("#24282c", rough=0.3, fuzz=0, stuff="skin"), rim=Mat("#14181c", rough=0.3, fuzz=0), ways=[(1, 0.0, 0.25), (-1, 0.0, 0.25)], looks=("open", "soft"))
    r = np.random.default_rng(4)
    top = p.v[(np.abs(p.v[:, 0]) < 0.05) & (np.abs(p.v[:, 2] - 1.45) < 0.06)][:, 1].max()
    spout = m.bone("spout", (0, float(top), 1.45), "head")
    for i in range(240):  # Two plumes, as this kind of whale has.
        a, t, s = i * 2.4, (i + 0.5) / 240, 1 if i % 2 else -1
        w, q = 0.03 + 0.26 * t**1.4, 0.005 + 0.011 * r.random()
        at = (s * (0.05 + 0.3 * t) + math.sin(a) * w * r.uniform(0.2, 1), top + 1.25 * t - 0.4 * w * w, 1.45 - 0.3 * t + math.cos(a) * w * r.uniform(0.2, 1))
        m.solid(spout, WATER if i % 3 else FROTH, sphere((q, q * r.uniform(1.0, 2.6), q), 5).moved(at))
    mist = m.clay(k=0.08, detail=60, tris=1800, joint=0.01)
    for i in range(8):
        t, s = (i // 2) / 3, 1 if i % 2 else -1
        mist.ball(spout, (s * (0.06 + 0.26 * t), top + 0.1 + 1.0 * t, 1.42 - 0.24 * t), 0.05 + 0.15 * t, Mat("#e8eef0", rough=1, fuzz=1, stuff="vapour"), k=0.09)
    m.only("b", spout)
    m.pose("b", body=(-7, 0, 0), head=(-5, 0, 0), tail2=(8, 0, 0), tail4=(10, 0, 0), armL=(0, 0, 20), armR=(0, 0, -20))
    m.traits |= {"swims": 1, "strokes": "whale"}
    return m


@toy
def octopus() -> Model:
    """A giant Pacific octopus, scanned from a real one by ffishAsia and floraZia. It swims with its arms behind it."""
    m = Model("octopus", yaw=62)
    p = pelt(m, "octopus", [("body", ""), ("torso", "hips"), ("tail1", "tail$"), ("tail1.tail2", "tail2"), ("tail2.tail3", "tail")], Mat("#ffffff", rough=0.22, fuzz=0, stuff="skin"))
    m.traits["quad"] = 1
    p.grade((1.12, 0.82, 0.76), 1.06)
    m.pose("a", body=(-16, 0, 0), tail1=(8, 0, 0))
    m.pose("b", body=(-30, 0, 0), tail1=(16, 6, 0), tail2=(18, -8, 0), tail3=(16, 10, 0))
    m.traits |= {"swims": 1, "strokes": "octopus", "floats": 0.8}
    return m


@toy
def pufferfish() -> Model:
    """A puffer that has taken fright, scanned from a real one by ffishAsia and floraZia."""
    m = Model("pufferfish", yaw=54)
    p = pelt(m, "puffer", [("body", ""), ("torso", "hips"), ("armL", "finL"), ("armR", "finR"), ("tail1", "tail$"), ("tail1.tail2", "tail")], Mat("#ffffff", rough=0.2, fuzz=0, stuff="scales"))
    m.traits["quad"] = 1
    p.grade((1.16, 1.12, 0.96), 0.92)
    m.pose("b", torso=dict(s=(1.12, 1.12, 1.04)), armL=(0, -16, 24), armR=(0, 16, -24), tail1=(0, 14, 0))
    m.traits |= {"swims": 1, "strokes": "puffer", "floats": 0.7}
    return m


def _splash(m: Model, at: Vec, wide: float, high: float, count: int = 70) -> None:
    splash = m.bone("splash", at, "root")
    r = np.random.default_rng(2)
    for i in range(count):
        a, q, s = r.uniform(0, 6.28), r.uniform(0.15, 1) * wide, r.uniform(0.012, 0.034) * high
        m.solid(splash, WATER if i % 4 else FROTH, sphere((s, s * r.uniform(1, 1.9), s), 7).moved((at[0] + math.sin(a) * q, at[1] + r.uniform(0.0, 0.8) * high * (1 - 0.6 * q / wide), at[2] + math.cos(a) * q)))
    m.only("b", splash)


@toy
def fish() -> Model:
    """A pumpkinseed sunfish, after the one by the Digital Life Project."""
    m = Model("fish", yaw=62)
    groups = [("body", ""), ("torso", r"Bone\.00[1-9]_|Bone\.010"), ("head", r"Bone\.0(05|11)_"), ("tail1", r"Bone_Arm"), ("tail1.tail2", r"Bone\.012")]
    p = pelt(m, "sunfish", [groups[0], groups[2], groups[1], *groups[3:]], Mat("#ffffff", rough=0.16, fuzz=0, stuff="scales"), pivots={"torso": r"Bone\.003", "head": r"Bone\.005"})
    p.grade((1.5, 1.18, 0.9), 0.96)
    warm = smooth(-p.v[:, 1], -0.62, -0.2)
    p.tint(warm, "#e07820", 0.42)
    _splash(m, (0, 0.05, 0), 0.34, 0.6)
    m.pose("b", body=dict(r=(-26, 0, 0)), tail1=(0, 24, 0), tail2=(0, 18, 0))
    m.traits |= {"swims": 1, "strokes": "fish"}
    return m


@toy
def dolphin() -> Model:
    """A bottlenose dolphin, after the one by the Digital Life Project."""
    m = Model("dolphin", yaw=62)
    groups = [("body", ""), ("torso", r"MAIN|dorsal|spine\.00[12]_"), ("head", "head|jaw"), ("armL", r"(scapula|flipper)\.L"), ("armR", r"(scapula|flipper)\.R"), ("tail1", r"spine\.003_"), ("tail1.tail2", r"spine\.004_"), ("tail2.tail3", r"spine\.005_"), ("tail3.tail4", r"spine\.006_"), ("tail4.tail5", r"spine\.007_|fluke")]
    m.traits["quad"] = 1
    p = pelt(m, "dolphin", groups, Mat("#ffffff", rough=0.14, fuzz=0, stuff="plain"), pivots={"torso": "MAIN", "head": "head", "armL": r"scapula\.L", "armR": r"scapula\.R"})
    p.grade((0.86, 1.0, 1.06), 1.0)
    _splash(m, (0, 0.0, -1.5), 0.55, 1.1, 90)
    m.pose("a", body=(4, 0, 0))
    m.pose("b", body=dict(r=(-34, 0, 0), t=(0, 0.3, 0)), tail1=(-8, 0, 0), tail2=(-12, 0, 0), tail3=(-12, 0, 0), tail4=(-10, 0, 0), head=(12, 0, 0), armL=(0, 0, 22), armR=(0, 0, -22))
    m.traits |= {"swims": 1, "strokes": "dolphin"}
    return m


# --- on land, long ago ---------------------------------------------------------------------------

def _on_skin(p: Pelt, at: Vec, r: float) -> tuple[float, float, float, float]:
    """An eye, on the nearest place of the skin."""
    q = p.v[np.argmin(np.linalg.norm(p.v - vec(at), axis=1))]
    return (float(q[0]), float(q[1]), float(q[2]), r)


def _triceratops(name: str, yaw: float, warm: tuple[float, float, float]) -> tuple[Model, Pelt]:
    """After the photogrammetry by aumakua."""
    m = Model(name, yaw=yaw)
    p = pelt(m, "triceratops", frames.PILLARS.groups, Mat("#ffffff", rough=0.72, fuzz=0, stuff="scales"), pivots=frames.PILLARS.pivots)
    m.traits |= {"quad": 1, "habit": "dinosaur"}
    p.grade(warm, 0.88)
    x, y, z = p.v.T
    p.tint(smooth(-p.n[:, 1], 0.25, 0.8) * (y > 0.2) * (y < 0.6) * 0.8, "#b8a486", 0.5)
    frill = p.pull("head|neck") * (z > 0.3) * (z < 0.62) * (y > 0.72)
    p.tint(frill * smooth(noise(p.v, 14, 3), 0.0, 0.3), "#a8502c", 0.55)
    p.face = turn((10, -12, 0)).astype(F)
    return m, p


def _trike_eyes(m: Model, p: Pelt, at: Sequence[Vec], r: float, looks: tuple[str, str]) -> None:
    look(m, p, iris="#b8781c", white="#2c2014", pupil=24, ring=66, lid=hide("#5c5040", 0.6), rim=hide("#2c241c", 0.5), at=[_on_skin(p, q, r) for q in at], ways=[(0.95, 0.05, 0.3), (-0.98, 0.05, 0.1)], looks=looks)


@toy
def triceratops() -> Model:
    m, p = _triceratops("triceratops", 50, (1.75, 1.42, 1.08))
    _trike_eyes(m, p, ((-0.02, 0.71, 0.72), (-0.2, 0.71, 0.7)), 0.017, ("open", "cross"))
    m.pose("b", neck=(-8, 0, 0), head=(-8, 0, 6), legFL=(-30, 0, 0), kneeFL=(40, 0, 0), body=dict(r=(-4, 0, 0)), tail1=(0, 22, 0))
    return m


@toy
def baby_trike() -> Model:
    """The same animal a few weeks old: short horns, a short frill and a short tail."""
    m, p = _triceratops("baby-trike", 42, (2.1, 1.62, 1.05))
    head_ = p.pull("head|neck")
    p.shape(np.ones(len(p.v)), (0, 0, 0), (1, 1, 0.82))
    p.joints[:, 2] *= 0.82
    p.eyes = p.eyes
    x, y, z = p.v.T
    horns = head_ * smooth(y, 0.77, 0.84) * (z > 0.5)
    p.shape(horns, (-0.12, 0.79, 0.62), (0.75, 0.42, 0.6))
    p.shape(p.pull("tail"), tuple(p.at("tail$")), (0.9, 0.9, 0.62))
    at = p.at("neck").copy()
    p.shape(head_, tuple(at), (1.22, 1.16, 1.1))
    eyes_ = [tuple(at + (vec(q) * vec((1, 1, 0.82)) - at) * vec((1.22, 1.16, 1.1))) for q in ((-0.02, 0.71, 0.72), (-0.2, 0.71, 0.7))]
    _trike_eyes(m, p, eyes_, 0.028, ("open", "wide"))
    m.pose("b", body=dict(r=(-6, 0, 0)), legFL=(-34, 0, 0), kneeFL=(46, 0, 0), head=(-6, 0, 8), tail1=(0, 26, 0))
    return m


@toy
def brachiosaurus() -> Model:
    """After the long-necked one by PusztaiAndras. The leaves it finds are the studio's own."""
    m = Model("brachiosaurus", yaw=24)
    p = pelt(m, "longneck", frames.PILLARS.groups, Mat("#ffffff", rough=0.72, fuzz=0, stuff="leather"), pivots=frames.PILLARS.pivots)
    m.traits |= {"quad": 1, "habit": "giant"}
    light = (p.rgb @ vec((0.35, 0.4, 0.25)))[:, None]
    p.rgb = (p.rgb * vec((1.1, 1.0, 0.86)) * 0.6 + np.array(Mat("#7c7c5c").rgb) * light * 1.7 * 0.4).astype(F)
    p.rgb *= (0.6 + 0.3 * noise(p.v, 12, 3))[:, None]
    x, y, z = p.v.T
    back = smooth(p.n[:, 1], 0.2, 0.9)
    p.tint(back * smooth(noise(p.v, 9, 5) + 0.25 * np.sin(z * 34 + 3 * noise(p.v, 5, 2)), 0.45, 0.75), "#3c4030", 0.5)
    at = p.v[p.pull("head") > 0.8]
    mid = (at[:, 0].min() + at[:, 0].max()) / 2
    look(m, p, iris="#a8701c", white="#2c2014", pupil=30, ring=66, lid=hide("#5c5c48", 0.6), rim=hide("#24241c", 0.5), at=[_on_skin(p, (mid + s * 0.04, 0.966, 0.692), 0.0125) for s in (1, -1)], ways=[(0.97, 0.1, 0.2), (-0.97, 0.1, 0.2)], looks=("open", "soft"))
    mouth = at[np.argmax(at[:, 2])] + vec((0, -0.018, -0.006))
    twig = m.bone("leaves", tuple(mouth), "neck.head" if "neck.head" in m.bones else "head")
    line = curve([tuple(mouth + vec(q)) for q in ((-0.13, 0.0, -0.01), (0, -0.006, 0.012), (0.11, 0.02, 0.0), (0.17, 0.06, -0.01))], 14)
    m.solid(twig, Mat("#5c4830", rough=0.8, fuzz=0, stuff="bark"), rod([tuple(q) for q in line], [0.006, 0.005, 0.0025], 7, 14))
    g = np.random.default_rng(5)
    spots = line[g.integers(0, 15, 64)] + g.normal(0, 0.004, (64, 3))
    m.solid(twig, leafy("#4c6c28"), leaves(spots.astype(F), unit(g.normal(0, 1, (64, 3)) + vec((0.3, 0.2, 0.1))), 0.055, 4, "oval"))
    m.only("b", twig)
    m.pose("b", body=dict(r=(-7, 0, 0)), neck=(-10, 0, 0), head=(10, 0, 6), legFL=(-14, 0, 0), kneeFL=(26, 0, 0), tail1=(4, 16, 0), tail2=(0, 18, 0))
    return m


@toy
def ankylosaurus() -> Model:
    """After the one by InaLaAtzu."""
    m = Model("ankylosaurus", yaw=54)
    p = pelt(m, "ankylosaurus", [("torso.head", "head") if g[0] == "neck.head" else g for g in frames.PILLARS.groups if g[0] != "torso.neck"], Mat("#ffffff", rough=0.7, fuzz=0, stuff="scales"), pivots=frames.PILLARS.pivots)
    m.traits |= {"quad": 1, "habit": "dinosaur"}
    light = (p.rgb @ vec((0.35, 0.4, 0.25)))[:, None]
    p.rgb = (p.rgb * vec((1.25, 0.95, 0.8)) * 0.55 + np.array(Mat("#8c7a5c").rgb) * light * 1.9 * 0.45).astype(F)
    p.rgb *= (0.88 + 0.3 * noise(p.v, 16, 3))[:, None]
    look(m, p, iris="#b87820", white="#2c2014", pupil=24, ring=66, lid=hide("#4c4830", 0.6), rim=hide("#2c241c", 0.5), at=[_on_skin(p, (s * 0.13, 0.515, 0.965), 0.017) for s in (1, -1)], ways=[(1, 0.05, 0.3), (-1, 0.05, 0.3)], looks=("open", "cross"))
    m.pose("b", head=(-10, 0, 6), tail1=(-10, 26, 0), tail2=(-14, 30, 0))
    return m


@toy
def plesiosaur() -> Model:
    """After the one by Leo Kerjean."""
    m = Model("plesiosaur", yaw=34)
    groups = [("body", ""), ("torso", "hips"), ("neck", "neck[12]?$"), ("neck.neck2", "neck"), ("neck2.head", "head"), ("armL", "armL"), ("armR", "armR"), ("legL", "legL"), ("legR", "legR"), ("tail1", "tail$"), ("tail1.tail2", "tail")]
    p = pelt(m, "plesiosaur", groups, Mat("#ffffff", rough=0.26, fuzz=0, stuff="skin"))
    m.traits |= {"quad": 1, "swims": 0.4, "strokes": "plesiosaur"}
    p.grade((0.82, 0.95, 1.05), 0.95)
    look(m, p, iris="#c89830", white="#2c2014", pupil=24, ring=66, lid=hide("#3c4438", 0.5), rim=hide("#1c2420", 0.5), at=[_on_skin(p, (0.5, 0.985, q), 0.014) for q in (1.12, 0.98)][::-1], ways=[(0.4, 0.3, -0.9), (0.4, 0.3, 0.9)], looks=("open", "open"))
    _splash(m, (0.0, 0.05, 0.1), 0.6, 0.5, 80)
    m.pose("b", neck=(-10, 0, 0), neck2=(-8, 0, 0), body=dict(r=(-5, 0, 0)), armL=(0, 0, 24), armR=(0, 0, -24), tail1=(0, 20, 0))
    return m


# --- small animals of the wood -------------------------------------------------------------------


@toy
def snail() -> Model:
    """After the one by misfit410."""
    m = Model("snail", yaw=56)
    stalks = {t: ((s * 0.1, 0.4, 0.78), (s * 0.26, 0.87, 0.93)) for s, t in LR}
    # The foot in five pieces, that melt into each other. The shell rides on the middle one.
    line = {"mid": 0.0, "front": 0.38, "face": 0.68, "rear": -0.5, "tip": -0.98}
    p = pelt(m, "snail", [("body", "mid"), ("shell", "house"), ("neck", "front"), ("neck.head", "face"), ("head.earL", "stalkL"), ("head.earR", "stalkR"), ("trail1", "rear"), ("trail1.trail2", "tip")], Mat("#ffffff", rough=0.2, fuzz=0, stuff="skin"), bones={
        "mid": (0, 0.1, 0), "house": (0, 0.2, -0.3), "front": (0, 0.2, 0.2), "face": (0, 0.24, 0.56), "stalkL": stalks["L"][0], "stalkR": stalks["R"][0], "rear": (0, 0.08, -0.2), "tip": (0, 0.06, -0.8),
    })
    shell_ = p.made("Shell")
    z = p.v[:, 2]
    p.weight[:] = 0
    for bone, up, down in (("tip", None, (-0.95, -0.65)), ("rear", (-0.95, -0.65), (-0.4, -0.05)), ("mid", (-0.4, -0.05), (0.12, 0.36)), ("front", (0.12, 0.36), (0.48, 0.68)), ("face", (0.48, 0.68), None)):
        p.weight[:, p.names.index(bone)] = (smooth(z, *up) if up else 1) * (1 - smooth(z, *down) if down else 1)
    for t, (root_, end) in stalks.items():
        a, b = vec(root_), vec(end)
        along = (p.v - a) @ (b - a) / ((b - a) @ (b - a))
        off = np.linalg.norm(p.v - a - np.clip(along, 0, 1)[:, None] * (b - a), axis=1)
        mine = smooth(along, 0.0, 0.16) * (off < 0.12)
        p.weight *= (1 - mine)[:, None]
        p.weight[:, p.names.index(f"stalk{t}")] += mine
    p.belong("house", shell_)
    m.traits["quad"] = 1
    m.traits["crawls"] = 1
    p.bare(shell_, Mat("#ffffff", rough=0.22, fuzz=0, stuff="plain"))
    p.rgb = np.where(shell_[:, None], np.clip(p.rgb * vec((1.25, 1.05, 0.8)), 0, 1), p.rgb * vec((1.25, 1.08, 0.86))).astype(F)
    m.pose("b", neck=(4, 0, 0), head=dict(t=(0, -0.05, -0.16), r=(12, 0, 0)), earL=dict(s=(0.75, 0.35, 0.75)), earR=dict(s=(0.75, 0.35, 0.75)))
    return m


def _tailless(p: Pelt) -> None:
    p.f = p.f[~(p.pull("tail") > 0.5)[p.f].any(axis=1)]


def _squirrel(name: str, looks: tuple[str, str], yaw: float) -> tuple[Model, Pelt]:
    """A red squirrel. Underneath it is a mouse that sits up; the ears, the coat and the tail make the difference."""
    from fable import _below, _grey_mouse

    m, p = _grey_mouse(name, "mouse-beg", looks, yaw)
    sits = Posture(p, "mouse-beg", "mouse-stand")
    _tailless(p)
    grain = 0.86 + 0.34 * noise(p.v, 18, 3)[:, None]
    under = smooth(_below(p), 0.25, 0.7) * (1 - 0.7 * p.pull("arm|leg"))
    face_ = p.pull("head")
    under = np.maximum(under * (1 - face_), face_ * smooth(-sits.v[:, 1], -0.86, -0.8) * smooth(sits.v[:, 2], 0.2, 0.34))
    red = np.array(Mat("#a04c1e").rgb) * grain
    p.rgb = (red * (1 - under[:, None]) + np.array(Mat("#ece0cc").rgb) * grain * under[:, None]).astype(F)
    p.what[:] = 0
    p.long = (0.034 * (1 - 0.5 * face_) * (1 - 0.6 * p.pull("(arm|leg)[LR][23]"))).astype(F)
    eyes_ = p.eyes[:, :3]
    near = np.min([np.linalg.norm(p.v - e, axis=1) for e in eyes_], axis=0)
    p.tint(smooth(-near, -0.062, -0.045), "#e8d4b8", 0.7)
    p.long = np.where(near < 0.05, 0, p.long)
    nose = p.v[face_ > 0.5][p.v[face_ > 0.5][:, 2].argmax()]
    tip = np.linalg.norm(p.v - nose, axis=1) < 0.024
    p.tint(tip * 1.0, "#2c1c18").bare(tip, Mat("#ffffff", rough=0.3, fuzz=0, stuff="leather"))
    for s in (1, -1):  # Tufts on its ears.
        ear = (face_ > 0.5) & (p.v[:, 0] * s > 0.03)
        top = p.v[ear][sits.v[ear][:, 1].argmax()]
        g = np.random.default_rng(3)
        for _ in range(46):
            a = top + vec((g.normal(0, 0.014), g.uniform(-0.05, 0.0), g.normal(0, 0.014)))
            way = unit(vec((s * 0.12 + g.normal(0, 0.1), 1, -0.12 + g.normal(0, 0.1))))
            m.solid("head", Mat("#7c3410", rough=0.8, fuzz=0.3, stuff="fur"), rod([a, a + way * g.uniform(0.05, 0.1)], [0.0035, 0.0006], 4, 3))
    # The tail, on two bones, as thick as the rest of it.
    hips = sits.new[p.names.index("tail")]
    path = sits.back("tail$", [hips + vec(q) for q in ((0, 0.02, 0.04), (0.02, 0.0, -0.12), (0.05, 0.16, -0.24), (0.07, 0.44, -0.24), (0.08, 0.68, -0.16), (0.09, 0.8, -0.24), (0.09, 0.76, -0.36))])
    hips = p.at("tail$")
    one, two = m.bones["tail1"], m.bones["tail2"]
    for last in ("tail5", "tail4", "tail3"):  # Two are enough for a brush.
        del m.bones[last]
    p.groups = [g for g in p.groups if g[0] in m.bones]
    one.at, two.at = hips.copy(), vec(path[3]).copy()
    c = m.clay(k=0.03, detail=80, tris=2200, joint=0.05)
    brush, tip_ = coat("#94401a", 0.13), coat("#b46430", 0.13)
    c.tube(["tail1", "tail2"], [tuple(q) for q in path], [0.03, 0.05, 0.066, 0.07, 0.064, 0.044, 0.016], [brush, brush, tip_, brush], 24, 0.03)
    line = curve([tuple(q) for q in path], 30)
    flow = unit(np.gradient(line, axis=0))
    for bone in ("tail1", "tail2"):
        m.comb(bone, lambda q: flow[np.linalg.norm(q[:, None] - line[None], axis=2).argmin(axis=1)])
    return m, p


def _mouth(p: Pelt) -> list[float]:
    """Just under its nose, where it holds what it takes along."""
    face_ = p.v[p.pull("head") > 0.5]
    nose = face_[face_[:, 2].argmax()]
    return [round(float(q), 3) for q in nose + vec((0, -0.045, -0.01))]


@toy
def squirrel() -> Model:
    from forest import acorn_

    m, p = _squirrel("squirrel", ("open", "shut"), 34)
    m.traits["carries"] = {"nut": _mouth(p)}
    nut = m.bone("nut", (0, 0.52, 0.26), "root")
    acorn_(m, nut, (0.0, 0.5, 0.27), 0.045)
    m.only("a", nut)
    m.pose("a", armL=(-30, -30, 0), armR=(-30, 30, 0))
    m.pose("b", ribs=dict(s=(1.02, 1.0, 1.02)), neck=(10, 0, 0), head=(26, 0, 14), tail1=(10, 14, 0), tail2=(20, 0, 0))
    return m


@toy
def squirrel_helper() -> Model:
    """On its branch, with a bunch of grapes to give away."""
    from fable import GRAPE, _leaf_on, bark, cluster, limb, wander

    m, p = _squirrel("squirrel-helper", ("open", "soft"), -20)
    m.traits["carries"] = {"bunch": _mouth(p)}
    bunch = m.bone("bunch", (0, 0.5, 0.4), "root")
    cluster(m, (0, 0.53, 0.4), 0.3, 0.036, GRAPE, 6, bunch)
    line = wander((-1.0, -0.075, 0.05), (1.0, -0.03, -0.02), 14, 0.03, 9)
    line[:, 1] = np.minimum(line[:, 1], -0.045)
    m.solid("root", bark("#6c5a44", along="x"), limb(line, 0.07, 0.04, 14, lumps=0.16, seed=3))
    for x, way in ((0.75, (0.7, 0.5, 0.4)), (-0.75, (-0.6, 0.6, 0.4)), (0.5, (0.3, -0.6, 0.7))):
        _leaf_on(m, "root", (x, -0.02, 0.05), way, 0.32, 0.1)
    m.pose("a", armL=(-34, -26, 0), armR=(-34, 26, 0))
    m.pose("b", armL=(-60, -10, 0), armR=(-60, 10, 0), bunch=dict(t=(-0.4, -0.45, 0.2), r=(0, 0, -20)), head=(6, 0, 6))
    return m


def _prickles(m: Model, p: Pelt, bone: str, where: np.ndarray, count: int, long: float, wide: float, lean: float = 0.8) -> None:
    """Stiff quills, pale at both ends and dark in the middle, on part of the skin."""
    r = np.random.default_rng(2)
    f = p.f[where[p.f].all(axis=1)]
    a, b, c = (p.v[f[:, k]] for k in range(3))
    area = np.linalg.norm(np.cross(b - a, c - a), axis=1)
    pick = r.choice(len(f), count, p=area / area.sum())
    u, w = r.random(count), r.random(count)
    over = u + w > 1
    u, w = np.where(over, 1 - u, u), np.where(over, 1 - w, w)
    at = a[pick] + (b - a)[pick] * u[:, None] + (c - a)[pick] * w[:, None]
    n = p.n[f[pick, 0]]
    spine = unit(p.at("hips") - p.at("head"))
    d = unit(n + spine * lean + r.normal(0, 0.2, n.shape))
    x = unit(np.cross(d, vec((0.3, 1, 0.2))))
    z = np.cross(d, x)
    size = long * r.uniform(0.75, 1.15, count)
    v, tone, normal = [], [], []
    for t, fat, k in ((0, 1.0, 1.2), (0.3, 1.0, 0.36), (0.78, 0.7, 0.42), (1, 0.0, 1.7)):
        for q in range(3):
            out = x * math.sin(q * 2.094) + z * math.cos(q * 2.094)
            v.append(at + d * (t * size)[:, None] + out * wide * fat)
            normal.append(unit(out + d * 0.2))
            tone.append(np.full((count, 3), k))
    v_, n_, t_ = (np.stack(q, axis=1).reshape(-1, 3).astype(F) for q in (v, normal, tone))
    one = np.array([(row * 3 + q, row * 3 + (q + 1) % 3, row * 3 + 3 + q) for row in range(3) for q in range(3)] + [(row * 3 + (q + 1) % 3, row * 3 + 3 + (q + 1) % 3, row * 3 + 3 + q) for row in range(3) for q in range(3)])
    m.solid(bone, Mat("#8c7454", rough=0.5, fuzz=0, stuff="plain"), Solid(v_, n_, (one[None] + np.arange(count)[:, None, None] * 12).reshape(-1, 3), t_))


def _hedgehog(name: str, found: str, looks: tuple[str, str], yaw: float) -> tuple[Model, Pelt]:
    """A small animal with a long nose, underneath all those prickles. It is the mouse again."""
    from fable import _below, _grey_mouse

    m, p = _grey_mouse(name, found, looks, yaw)
    _tailless(p)
    face_, limbs = p.pull("head"), p.pull("arm|leg")
    below = _below(p)
    grain = 0.86 + 0.34 * noise(p.v, 18, 3)[:, None]
    p.what[:] = 0
    p.rgb = (np.array(Mat("#a88c68").rgb) * grain).astype(F)
    nose = p.v[face_ > 0.5][p.v[face_ > 0.5][:, 2].argmax()]
    far = np.linalg.norm(p.v - nose, axis=1)
    p.tint(face_ * smooth(-far, -0.3, -0.1), "#5c4430", 0.8).tint(p.pull("(arm|leg)[LR][234]"), "#6c5440", 0.7)
    p.long = (0.04 * (1 - 0.55 * face_) * (1 - 0.6 * p.pull("(arm|leg)[LR][23]"))).astype(F)
    tip = far < 0.03
    p.tint(tip * 1.0, "#14100e").bare(tip, Mat("#ffffff", rough=0.2, fuzz=0, stuff="leather"))
    eyes_ = p.eyes[:, :3]
    near = np.min([np.linalg.norm(p.v - e, axis=1) for e in eyes_], axis=0)
    p.long = np.where(near < 0.06, 0, p.long)
    brow = p.eyes[0, :3]
    back = (below < 0.42) & (limbs < 0.4) & ((face_ < 0.5) | (far > np.linalg.norm(brow - nose) * 1.42))
    back = p.calm(back, 4)
    p.tint(back * 1.0, "#3c2e22", 0.8)
    _prickles(m, p, "torso", back & (face_ < 0.5), 2300, 0.17, 0.0065)
    _prickles(m, p, "head", back & (face_ >= 0.5), 420, 0.12, 0.006)
    return m, p


@toy
def hedgehog() -> Model:
    m, _ = _hedgehog("hedgehog", "mouse-run", ("open", "shut"), 40)
    m.pose("a", head=(6, 0, 0))
    m.pose("b", body=dict(t=(0, -0.16, 0)), neck=(8, 0, 0), head=(20, 0, 8), armL=(-50, 0, 0), armR=(-50, 0, 0), legL=(-30, 0, 0), legR=(-30, 0, 0))
    return m


@toy
def hedgehog_cheer() -> Model:
    m, _ = _hedgehog("hedgehog-cheer", "mouse-beg", ("open", "wide"), 26)
    m.pose("a", armL=(-20, -10, 0), armR=(-20, 10, 0), head=(4, 0, 0))
    m.pose("b", armL=(-86, 0, 24), armR=(-86, 0, -24), head=(-12, 0, -5))
    return m


# --- into space ----------------------------------------------------------------------------------
