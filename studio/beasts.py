"""The real animals in the books: who made them, how they are standing, and how much of them is kept. Used by studio/tame.py."""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Beast:
    #: Turns the animal about the upright until it looks at the reader, in degrees.
    turn: float = 0
    #: Then tips it forwards onto its feet, in degrees.
    tip: float = 0
    tris: int = 9000
    #: Bones to turn, in order, each with degrees about the animal's own left, up and forwards.
    pose: tuple[tuple[str, tuple[float, float, float]], ...] = ()
    #: Start from the skeleton at rest, or from a frame of its animation.
    still: bool = True
    frame: int = 0
    #: Only these objects, or all but these.
    keep: str = ""
    drop: str = ""
    #: The share of its height, from the ground up, that is only a stand.
    floor: float = 0
    #: Bones of its tail, which lies on the ground rather than goes through it.
    tail: str = ""
    #: How many points across the picture of the coat is made before it is looked at.
    detail: int = 1024
    #: The objects that are its eyes: only their places are kept, for the studio's own eyes, which can blink.
    eyes: str = ""
    #: Bones whose hair lies back along them, towards the tail.
    against: str = ""
    #: A skeleton for an animal that came without one: chains of joints, measured on the animal as it stands, one unit tall and
    #: looking at the reader. `*` in a name makes a left one and its mirror image. "name<parent" says what a chain hangs from.
    bones: tuple[tuple[str, tuple[tuple[float, float, float], ...]], ...] = ()
    #: Eyes that are part of the skin: where the left one is, how big, and the bone it goes with.
    eye: tuple[float, float, float, float, str] | None = None


def both(*pose):
    """The same turn for the left and the right: `*` stands for the side, and what turns outwards is mirrored."""
    out = []
    for name, (x, y, z) in pose:
        if "*" in name:
            out += [(name.replace("*", "L"), (x, y, z)), (name.replace("*", "R"), (x, -y, -z))]
        else:
            out.append((name, (x, y, z)))
    return tuple(out)


LIONESS = dict(drop="Ico|Object_9|Object_10", eyes="Object_10", tail="Rabo", against="Pescoco|Cabeca|Maxilar|Coluna|root")
#: The jaw is wide open in the model.
SHUT, CALM = ("Maxilar", (-27, 0, 0)), ("Maxilar", (-24, 0, 0))
DOWN = both(
    (r"Braco\.*", (28, 0, 8)), (r"Antebraco\.*", (-120, 0, 0)), (r"Mao1\.*", (14, 0, 0)), (r"Mao2\.*", (74, 0, 0)),
    (r"Femur\.*", (-70, 0, 20)), (r"Canela\.*", (76, 0, 0)), (r"Metatarso\.*", (-98, 0, 0)), (r"Pe\.*", (92, 0, 0)),
    ("Rabo1", (-20, 8, 0)), ("Rabo2", (8, 14, 0)), ("Rabo3", (24, 20, 0)), ("Rabo4", (22, 24, 0)), ("Rabo5", (12, 26, 0)), ("Rabo6", (2, 26, 0)), ("Rabo7", (-6, 24, 0)), ("Rabo8", (-10, 20, 0)),
)

MEERKAT = dict(
    keep=r"0\.001$", eyes="eyes", against="spine|neck|head|hips",
    bones=(
        ("hips", ((0, 0.36, 0.07), (0, 0.55, 0.09))), ("spine<hips", ((0, 0.55, 0.09), (0, 0.77, 0.09))), ("neck<spine", ((0, 0.79, 0.09), (0, 0.89, 0.1))), ("head<neck", ((0, 0.9, 0.1), (0, 0.96, 0.24))),
        ("arm*<spine", ((0.075, 0.73, 0.1), (0.1, 0.62, 0.09), (0.045, 0.53, 0.2), (0.035, 0.48, 0.22))), ("leg*<hips", ((0.06, 0.34, 0.08), (0.1, 0.27, 0.14), (0.07, 0.14, 0.07), (0.065, 0.02, 0.07), (0.065, 0.01, 0.13))),
        ("tail<hips", ((0, 0.28, 0), (0, 0.17, -0.06), (0, 0.06, -0.13), (0, 0.01, -0.25))),
    ),
)
MOUSE = dict(
    tail="tail", against="spine|neck|head|hips", eye=(0.105, 0.8, 1.77, 0.045, "head"), detail=512,
    bones=(
        ("hips", ((0, 0.7, 0.3), (0, 0.78, 0.72))), ("spine<hips", ((0, 0.78, 0.72), (0, 0.72, 1.18))), ("neck<spine", ((0, 0.72, 1.18), (0, 0.76, 1.46))), ("head<neck", ((0, 0.77, 1.47), (0, 0.7, 1.92))),
        ("arm*<spine", ((0.26, 0.5, 1.18), (0.3, 0.3, 1.06), (0.3, 0.11, 1.24), (0.31, 0.03, 1.46))), ("leg*<hips", ((0.24, 0.52, 0.42), (0.34, 0.34, 0.6), (0.33, 0.15, 0.18), (0.35, 0.03, 0.5))),
        ("tail<hips", ((0, 0.58, 0.02), (0, 0.42, -0.35), (0, 0.22, -0.72), (0, 0.1, -1.1), (0, 0.04, -1.5), (0, 0.02, -1.95))),
    ),
)

#: Sitting up on its hind legs, with its tail along the ground.
BEG = both(
    ("hips", (-46, 0, 0)), ("spine", (-14, 0, 0)), ("neck", (10, 0, 0)), ("head", (44, 0, 0)), ("arm*", (18, 0, 0)), ("arm*2", (-26, 0, 0)), ("arm*3", (30, 0, 0)),
    ("leg*", (2, 0, 10)), ("leg*2", (30, 0, 0)), ("leg*3", (14, 0, 0)), ("tail", (70, 6, 0)), ("tail2", (10, 12, 0)), ("tail3", (-12, 18, 0)), ("tail4", (-8, 24, 0)), ("tail5", (0, 28, 0)),
)

BEASTS: dict[str, Beast] = {
    "meerkat": Beast(**MEERKAT, tris=7000),
    "mouse-run": Beast(**MOUSE, tris=7000, pose=both(("tail", (6, 10, 0)), ("tail3", (-4, -16, 0)), ("tail4", (0, -20, 0)), ("tail5", (0, -20, 0)))),
    "mouse-beg": Beast(**MOUSE, tris=7000, pose=BEG),
    "lion-roar": Beast(tip=90, **LIONESS, pose=(("Pescoco1", (-6, 0, 0)), ("Pescoco3", (4, 0, 0)), ("Maxilar", (6, 0, 0)))),
    "lion-stand": Beast(tip=90, **LIONESS, pose=(SHUT,)),
    "lion-sleep": Beast(tip=90, **LIONESS, pose=(SHUT, *DOWN, ("Pescoco1", (26, 0, 0)), ("Pescoco2", (16, 0, 0)), ("Pescoco3", (0, 10, 0)), ("Cabeca", (-36, 12, 0)))),
    "lion-lie": Beast(tip=90, **LIONESS, pose=(CALM, *DOWN, ("Pescoco1", (-20, 0, 0)), ("Pescoco2", (-10, 0, 0)), ("Pescoco3", (12, 0, 0)), ("Cabeca", (14, 0, 0)))),
    "lion-sit": Beast(tip=42, **LIONESS, pose=(CALM, *both(
        (r"Braco\.*", (46, 0, 0)), (r"Antebraco\.*", (4, 0, 0)),
        (r"Femur\.*", (-48, 0, 16)), (r"Canela\.*", (100, 0, 0)), (r"Metatarso\.*", (-104, 0, 0)), (r"Pe\.*", (98, 0, 0)),
        ("Pescoco1", (12, 0, 0)), ("Pescoco2", (10, 0, 0)), ("Pescoco3", (12, 0, 0)), ("Cabeca", (14, 0, 0)),
        ("Rabo1", (52, 10, 0)), ("Rabo2", (28, 14, 0)), ("Rabo3", (10, 18, 0)), ("Rabo4", (4, 22, 0)), ("Rabo5", (0, 24, 0)), ("Rabo6", (0, 24, 0)), ("Rabo7", (-6, 24, 0)), ("Rabo8", (-8, 24, 0)),
    ))),
}
