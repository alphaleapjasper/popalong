"""The real animals in the books: who made them, how they are standing, and how much of them is kept. Used by studio/tame.py."""
from __future__ import annotations

import re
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
    #: How much that rises for every step towards the reader, if the stand is not level.
    slope: float = 0
    #: Bones of its tail, which lies on the ground rather than goes through it.
    tail: str = ""
    #: How many points across the picture of the coat is made before it is looked at.
    detail: int = 1024
    #: How far bright parts of the coat are raised while it is made simpler, so that a pattern on a flat skin is not lost.
    relief: float = 0
    #: For machines with few corners and fine lettering: no edge may be longer than this share of its height before that.
    split: float = 0
    #: For machines: edges sharper than this stay sharp, in degrees.
    hard: float = 0
    #: How many times the skin is made rounder: once turns every face into four.
    round: int = 0
    #: Bones that hold an eyeball: where they are and how big is kept, for the studio's own eyes, but not the ball itself.
    sees: str = ""
    #: The objects that are its eyes: only their places are kept, for the studio's own eyes, which can blink.
    eyes: str = ""
    #: How many points each eyeball has, when they are loose pieces of the same object as the skin.
    ball: int = 0
    #: Loose pieces with fewer points than this are left out, but for claws: lashes and whiskers are the studio's to make.
    least: int = 0
    #: It has several skins in the same place, and only one of them is wanted.
    layers: bool = False
    #: Bones whose hair lies back along them, towards the tail.
    against: str = ""
    #: A skeleton for an animal that came without one: chains of joints, measured on the animal as it stands, one unit tall and
    #: looking at the reader. `*` in a name makes a left one and its mirror image. "name<parent" says what a chain hangs from.
    bones: tuple[tuple[str, tuple[tuple[float, float, float], ...]], ...] = ()
    #: How large a share of its points may find no bone by themselves before none of them is trusted. Teeth and tongues never find one.
    loose: float = 0.1
    #: Eyes that are part of the skin: where the left one is, how big, and the bone it goes with.
    eye: tuple[float, float, float, float, str] | None = None


#: A star on its own. In `.*` it means anything at all, as usual.
SIDE = r"(?<!\.)\*|(?<=\\\.)\*"


def both(*pose):
    """The same turn for the left and the right: `*` stands for the side, and what turns outwards is mirrored."""
    out = []
    for name, (x, y, z) in pose:
        if re.search(SIDE, name):
            out += [(re.sub(SIDE, "L", name), (x, y, z)), (re.sub(SIDE, "R", name), (x, -y, -z))]
        else:
            out.append((name, (x, y, z)))
    return tuple(out)


#: Who comes from Rocketbox, and what they are called there.
FOLK = {
    "boy": "Children/Male_Child_01", "girl": "Children/Female_Child_01", "firefighter-dark": "Professions/Fire_Male_01", "firefighter-tan": "Professions/Fire_Male_06",
    "firefighter-light": "Professions/Fire_Male_03", "countryman": "Professions/Wood_Male_01", "cook": "Professions/Chef_Female_01", "man": "Adults/Male_Adult_14",
}

#: The animals there.
FARM = {"cow": "Cow_Brown_01", "sheep": "Sheep_White_01", "deer": "Deer_Roe_Tabby_01", "sparrow": "Bird_Sparrow_01", "porker": "Pig_Pink_01", "mallard": "Bird_Duck_Male_01"}

#: The parts of a scan that are not the cube that was laid beside it for its colours.
SCAN = r"Object_([6-9]|1\d)$"
BARN = dict(tris=14000, round=2, detail=2048, relief=0.02)
LIONESS = dict(drop="Ico|Object_9|Object_10", eyes="Object_10", tail="Rabo", against="Pescoco|Cabeca|Maxilar|Coluna|root")
#: The jaw is wide open in the model.
SHUT, CALM = ("Maxilar", (-27, 0, 0)), ("Maxilar", (-24, 0, 0))
DOWN = both(
    (r"Braco\.*", (28, 0, 8)), (r"Antebraco\.*", (-120, 0, 0)), (r"Mao1\.*", (14, 0, 0)), (r"Mao2\.*", (74, 0, 0)),
    (r"Femur\.*", (-70, 0, 20)), (r"Canela\.*", (76, 0, 0)), (r"Metatarso\.*", (-98, 0, 0)), (r"Pe\.*", (92, 0, 0)),
    ("Rabo1", (-20, 8, 0)), ("Rabo2", (8, 14, 0)), ("Rabo3", (24, 20, 0)), ("Rabo4", (22, 24, 0)), ("Rabo5", (12, 26, 0)), ("Rabo6", (2, 26, 0)), ("Rabo7", (-6, 24, 0)), ("Rabo8", (-10, 20, 0)),
)

BEAR = dict(
    tris=10000, keep="BearLow", against="hips|spine|neck|head|jaw", eye=(0.031, 0.953, 0.125, 0.0105, "head"), bones=(
        ("hips", ((0, 0.34, -0.1), (0, 0.55, -0.1))), ("spine<hips", ((0, 0.55, -0.1), (0, 0.74, -0.07))), ("neck<spine", ((0, 0.77, -0.04), (0, 0.87, 0.02))), ("head<neck", ((0, 0.89, 0.03), (0, 0.92, 0.2))), ("jaw<head", ((0, 0.87, 0.08), (0, 0.82, 0.18))),
        ("arm*<spine", ((0.14, 0.71, -0.05), (0.3, 0.62, -0.06), (0.42, 0.53, 0.03), (0.44, 0.48, 0.06))), ("leg*<hips", ((0.09, 0.34, -0.06), (0.11, 0.18, -0.02), (0.11, 0.04, -0.08), (0.11, 0.02, 0.02))),
    ),
)
MEERKAT = dict(
    loose=0.2, keep=r"0\.001$", eyes="eyes", against="spine|neck|head|hips",
    bones=(
        ("hips", ((0, 0.36, 0.07), (0, 0.55, 0.09))), ("spine<hips", ((0, 0.55, 0.09), (0, 0.77, 0.09))), ("neck<spine", ((0, 0.79, 0.09), (0, 0.84, 0.095))), ("head<neck", ((0, 0.9, 0.1), (0, 0.93, 0.24))),
        ("belly<spine", ((0, 0.6, 0.155), (0, 0.36, 0.17))),
        ("arm*<spine", ((0.075, 0.73, 0.1), (0.1, 0.62, 0.09), (0.045, 0.53, 0.2), (0.039, 0.5, 0.213), (0.034, 0.47, 0.225))), ("leg*<hips", ((0.06, 0.34, 0.08), (0.1, 0.27, 0.14), (0.07, 0.14, 0.07), (0.065, 0.02, 0.07), (0.065, 0.01, 0.13))),
        ("tail<hips", ((0, 0.28, 0), (0, 0.17, -0.06), (0, 0.06, -0.13), (0, 0.01, -0.25))),
    ),
)
MOUSE = dict(
    tail="tail", against="spine|neck|head|hips", eye=(0.105, 0.8, 1.77, 0.045, "head"), detail=512,
    bones=(
        ("hips", ((0, 0.7, 0.3), (0, 0.78, 0.72))), ("spine<hips", ((0, 0.78, 0.72), (0, 0.72, 1.18))), ("neck<spine", ((0, 0.72, 1.18), (0, 0.76, 1.46))), ("head<neck", ((0, 0.77, 1.47), (0, 0.7, 1.92))),
        ("arm*<spine", ((0.26, 0.5, 1.18), (0.3, 0.3, 1.06), (0.3, 0.11, 1.24), (0.305, 0.05, 1.37), (0.31, 0.02, 1.48))), ("leg*<hips", ((0.24, 0.52, 0.42), (0.34, 0.34, 0.6), (0.33, 0.15, 0.18), (0.34, 0.05, 0.36), (0.35, 0.02, 0.52))),
        ("tail<hips", ((0, 0.58, 0.02), (0, 0.42, -0.35), (0, 0.22, -0.72), (0, 0.1, -1.1), (0, 0.04, -1.5), (0, 0.02, -1.95))),
    ),
)

HARE = dict(eye=(0.062, 0.553, 0.4, 0.026, r"spine\.006"), tris=6500, detail=512, tail="tail", against="spine|face|Breast|belly|rootJoint")
#: They stick out sideways in the model. A hare holds them up.
HARE_EARS = (("Bone", (0, 0, -30)), (r"Bone\.002", (0, 0, 30)))
#: The dog is every dog, and the fox and the wolf as well: see studio/cast/alive.py.
DOG = dict(ball=402, least=105, tris=9500, tail="tail", against="COG|pelvis|spine|chest|neck|head|jaw|nose|brow|squint|lip|breathe|root", drop="")
DOG_SHUT = ("jaw_jnt.*", (-7, 0, 0))
TORTOISE = dict(
    turn=-41.6, tris=9000, eyes="ojo", drop="ojo", against="shell|neck|head",
    bones=(
        ("shell", ((0, 0.55, -0.6), (0, 0.6, 0.45))), ("neck<shell", ((0, 0.55, 0.5), (0, 0.72, 0.68))), ("head<neck", ((0, 0.8, 0.72), (0, 0.84, 1.02))),
        ("arm*<shell", ((0.3, 0.42, 0.46), (0.34, 0.36, 0.72), (0.36, 0.12, 0.78), (0.36, 0.03, 0.84))), ("leg*<shell", ((0.42, 0.34, -0.5), (0.52, 0.22, -0.68), (0.56, 0.08, -0.72), (0.58, 0.03, -0.62))),
    ),
)

#: Sitting up on its hind legs, with its tail along the ground.
BEG = both(
    ("hips", (-46, 0, 0)), ("spine", (-14, 0, 0)), ("neck", (10, 0, 0)), ("head", (44, 0, 0)), ("arm*", (18, 0, 0)), ("arm*2", (-26, 0, 0)), ("arm*3", (30, 0, 0)),
    ("leg*", (2, 0, 10)), ("leg*2", (30, 0, 0)), ("leg*3", (14, 0, 0)), ("tail", (70, 6, 0)), ("tail2", (10, 12, 0)), ("tail3", (-12, 18, 0)), ("tail4", (-8, 24, 0)), ("tail5", (0, 28, 0)),
)

#: Birds are held up by two legs, and their wings are folded over their backs.
HEN = dict(turn=-90, against="hips|neck|head", tail="", bones=(
    ("hips", ((0, 0.46, -0.16), (0, 0.5, 0.2))), ("neck<hips", ((-0.03, 0.62, 0.27), (-0.07, 0.82, 0.34))), ("head<neck", ((-0.085, 0.85, 0.36), (-0.09, 0.88, 0.49))), ("tail<hips", ((0.04, 0.58, -0.28), (0.1, 0.68, -0.48))),
    ("wingL<hips", ((0.17, 0.62, 0.14), (0.21, 0.52, -0.22))), ("wingR<hips", ((-0.19, 0.62, 0.16), (-0.16, 0.52, -0.18))),
    ("legL<hips", ((0.11, 0.42, -0.03), (0.13, 0.33, 0.06), (0.13, 0.19, -0.1), (0.13, 0.05, -0.12), (0.13, 0.02, 0.0))), ("legR<hips", ((-0.07, 0.42, 0.05), (-0.09, 0.33, 0.13), (-0.09, 0.19, 0.02), (-0.09, 0.05, 0.06), (-0.11, 0.02, 0.18))),
))
PENGUIN = dict(against="hips|neck|head", bones=(
    ("hips", ((0, 0.1, -0.05), (0, 0.6, 0.05))), ("neck<hips", ((0, 0.68, 0.09), (0, 0.8, 0.11))), ("head<neck", ((-0.01, 0.85, 0.12), (-0.17, 0.87, 0.15))),
    ("wingL<hips", ((0.15, 0.55, 0.1), (0.24, 0.3, 0.26))), ("wingR<hips", ((-0.14, 0.52, 0.02), (-0.24, 0.22, 0.03))), ("legL<hips", ((0.08, 0.2, -0.02), (0.1, 0.12, 0.02), (0.11, 0.035, -0.02), (0.13, 0.02, 0.12))), ("legR<hips", ((-0.07, 0.2, -0.02), (-0.08, 0.12, 0.02), (-0.09, 0.035, -0.02), (-0.09, 0.02, 0.12))), ("tail<hips", ((0, 0.1, -0.2), (0, 0.02, -0.28))),
))
FLAMINGO = dict(against="hips|neck|head", drop="", bones=(
    ("hips", ((0.02, 0.62, -0.18), (0.02, 0.62, 0.1))), ("neck<hips", ((0.02, 0.6, 0.12), (0.02, 0.7, 0.19), (0.02, 0.84, 0.14), (0.02, 0.96, 0.17))), ("head<neck3", ((0.02, 0.96, 0.2), (0.02, 0.88, 0.29))),
    ("legR<hips", ((-0.03, 0.57, -0.1), (-0.03, 0.5, -0.03), (-0.03, 0.28, -0.045), (-0.03, 0.04, -0.04), (-0.07, 0.01, 0.06))), ("legL<hips", ((0.07, 0.57, -0.1), (0.07, 0.5, -0.09), (0.04, 0.32, -0.27), (0.06, 0.15, -0.14), (0.09, 0.1, -0.03))), ("tail<hips", ((0.02, 0.56, -0.24), (0.02, 0.5, -0.3))), ("wingL<hips", ((0.1, 0.68, 0.06), (0.09, 0.6, -0.2))), ("wingR<hips", ((-0.06, 0.68, 0.06), (-0.05, 0.6, -0.2))),
))

BEASTS: dict[str, Beast] = {
    "train": Beast(tris=34000, drop="Object_31[2-6]$", detail=2048, relief=0.006, hard=42, split=0.08),
    "plane": Beast(tris=20000, turn=-166, detail=2048, relief=0.02, hard=42, split=0.05),
    "helicopter": Beast(tris=20000, turn=-90, drop="blinn", detail=4096, relief=0.01),
    "sailboat": Beast(tris=12000, turn=180, detail=2048, relief=0.01, hard=45),
    # People and farm animals from Microsoft's Rocketbox. They stand as they were made, with their arms out: studio/cast/folk.py poses them.
    **{who: Beast(tris=30000, round=2, detail=2048, relief=0.02, sees="[LR]Eye$") for who in FOLK},
    "cow": Beast(**BARN, eye=(0.074, 0.866, 0.645, 0.0175, "cow Head")),
    "sheep": Beast(**BARN, eye=(0.071, 0.894, 0.457, 0.0135, "sheep Head")),
    "deer": Beast(**BARN, eye=(0.066, 0.722, 0.722, 0.022, "roe_deer Head"), pose=both(("roe_deer Neck", (-42, 0, 0)), ("roe_deer * Clavicle", (42, 0, 0)), ("roe_deer Neck1", (-20, 0, 0)), ("roe_deer Neck2", (4, 0, 0)), ("roe_deer Head", (24, 0, 0)))),
    "sparrow": Beast(**BARN, eye=(0.076, 0.9, 0.375, 0.026, "sparrow Head"), pose=(("sparrow Mouth", (-9, 0, 0)),)),
    "porker": Beast(**BARN, eye=(0.108, 0.675, 0.712, 0.016, "pig Head"), pose=(("pig Xtra Mouth", (-12, 0, 0)),)),
    "mallard": Beast(**BARN, eye=(0.042, 0.93, 0.355, 0.0125, "duck Head")),
    "frog": Beast(tris=13000, turn=90, tip=7, keep=SCAN, detail=4096, relief=0.02, eye=(0.148, 0.93, 0.59, 0.052, "head"), bones=(
        ("hips", ((0, 0.66, -0.42), (0, 0.7, 0))), ("spine<hips", ((0, 0.7, 0), (0, 0.78, 0.35))), ("head<spine", ((0, 0.84, 0.4), (0, 0.88, 0.76))), ("jaw<head", ((0, 0.79, 0.42), (0, 0.76, 0.76))),
        ("arm*<spine", ((0.2, 0.68, 0.28), (0.41, 0.42, 0.27), (0.52, 0.16, 0.4), (0.62, 0.04, 0.54))), ("leg*<hips", ((0.1, 0.66, -0.4), (0.5, 0.46, -0.42), (0.2, 0.46, -0.74), (0.68, 0.14, -0.66), (0.78, 0.04, -0.54))),
    ), pose=(("jaw", (-15, 0, 0)),)),
    "elephant": Beast(tris=16000, turn=-8.8, floor=0.09, slope=0.03, detail=4096, relief=0.02, bones=(
        ("hips", ((-0.045, 0.72, -0.5), (-0.045, 0.72, -0.05))), ("spine<hips", ((-0.04, 0.72, -0.05), (-0.03, 0.76, 0.15))), ("neck<spine", ((-0.02, 0.78, 0.2), (0.0, 0.8, 0.34))), ("head<neck", ((0.0, 0.84, 0.34), (0.05, 0.74, 0.5))),
        ("trunk<head", ((0.07, 0.72, 0.54), (0.12, 0.72, 0.66), (0.2, 0.84, 0.78), (0.3, 0.92, 0.86))), ("earL<head", ((0.1, 0.86, 0.3), (0.24, 0.78, 0.14))), ("earR<head", ((-0.1, 0.86, 0.3), (-0.26, 0.78, 0.2))),
        ("armL<spine", ((0.0, 0.646, 0.2), (0.01, 0.443, 0.265), (0.01, 0.259, 0.367), (0.0, 0.148, 0.404), (0.0, 0.11, 0.459))), ("armR<spine", ((-0.1, 0.646, 0.136), (-0.1, 0.443, 0.099), (-0.1, 0.259, 0.034), (-0.09, 0.148, 0.025), (-0.09, 0.11, 0.08))),
        ("legL<hips", ((0.03, 0.628, -0.344), (0.03, 0.379, -0.326), (0.04, 0.157, -0.271), (0.04, 0.11, -0.197))), ("legR<hips", ((-0.1, 0.628, -0.437), (-0.12, 0.379, -0.492), (-0.13, 0.157, -0.631), (-0.13, 0.11, -0.566))), ("tail<hips", ((-0.1, 0.62, -0.58), (-0.14, 0.57, -0.72), (-0.16, 0.6, -0.88))),
    )),
    "bee": Beast(tris=11000, turn=90, keep=SCAN, detail=4096, relief=0.02, bones=(("spine", ((0, 0.62, 0.05), (0, 0.62, 0.3))), ("hips<spine", ((0, 0.6, -0.05), (0, 0.6, -0.42))), ("head<spine", ((0, 0.5, 0.38), (0, 0.42, 0.5))))),
    "octopus": Beast(tris=16000, turn=-90, keep=SCAN, detail=4096, relief=0.03, bones=(("hips", ((-0.1, 0.42, 0.95), (-0.12, 0.42, 2.2))), ("tail<hips", ((0, 0.45, 0.7), (0, 0.5, 0.0), (0, 0.55, -0.8), (0.1, 0.7, -2.2))))),
    "puffer": Beast(tris=11000, turn=90, keep=SCAN, detail=4096, relief=0.02, bones=(("hips", ((0, 0.6, -0.2), (0, 0.6, 1.0))), ("tail<hips", ((-0.02, 0.52, -0.6), (-0.08, 0.55, -1.0), (-0.1, 0.55, -1.4))), ("fin*<hips", ((0.4, 0.68, 0.62), (0.56, 0.68, 0.5))))),
    "whale": Beast(tris=14000, keep="Whale|Baleen|Eyeball", drop="Lens|_1$", eyes="Eyeball", detail=2048, relief=0.04),
    "sunfish": Beast(tris=9000, detail=2048, relief=0.02),
    "dolphin": Beast(tris=11000, detail=2048, relief=0.03),
    "triceratops": Beast(tris=15000, turn=-65, detail=4096, relief=0.03, bones=(
        ("hips", ((-0.02, 0.68, -0.4), (0, 0.68, 0))), ("spine<hips", ((0, 0.68, 0), (0, 0.66, 0.25))), ("neck<spine", ((0, 0.7, 0.3), (-0.02, 0.74, 0.48))), ("head<neck", ((-0.03, 0.74, 0.5), (-0.17, 0.64, 0.98))),
        ("tail<hips", ((-0.12, 0.55, -0.5), (-0.2, 0.47, -0.62), (-0.28, 0.4, -0.76), (-0.38, 0.32, -1.02))), ("armL<spine", ((0.22, 0.5, 0.18), (0.27, 0.3, 0.16), (0.3, 0.13, 0.16), (0.31, 0.05, 0.18), (0.32, 0.02, 0.27))), ("armR<spine", ((-0.12, 0.5, 0.25), (-0.1, 0.3, 0.25), (-0.1, 0.14, 0.33), (-0.11, 0.05, 0.36), (-0.11, 0.02, 0.46))),
        ("legL<hips", ((0.14, 0.6, -0.2), (0.16, 0.34, -0.12), (0.13, 0.06, -0.16), (0.12, 0.02, -0.05))), ("legR<hips", ((-0.14, 0.6, -0.28), (-0.16, 0.34, -0.25), (-0.15, 0.06, -0.45), (-0.14, 0.02, -0.34))),
    )),
    "ankylosaurus": Beast(tris=15000, detail=2048, relief=0.03, bones=(
        ("hips", ((0, 0.65, 0), (0, 0.68, 0.3))), ("spine<hips", ((0, 0.68, 0.3), (0, 0.65, 0.75))), ("head<spine", ((0, 0.55, 0.9), (0, 0.45, 1.22))), ("tail<hips", ((0, 0.6, -0.1), (0, 0.56, -0.45), (0, 0.55, -0.8), (0, 0.55, -1.2))),
        ("arm*<spine", ((0.14, 0.46, 0.67), (0.17, 0.3, 0.58), (0.16, 0.13, 0.61), (0.14, 0.05, 0.62), (0.14, 0.02, 0.7))), ("leg*<hips", ((0.12, 0.42, 0.22), (0.1, 0.28, 0.25), (0.11, 0.06, 0.2), (0.11, 0.02, 0.29))),
    )),
    "plesiosaur": Beast(tris=13000, detail=4096, relief=0.03, bones=(
        ("hips", ((-0.15, 0.4, -0.55), (-0.15, 0.4, -0.05))), ("neck<hips", ((-0.13, 0.4, 0), (-0.1, 0.42, 0.4), (-0.08, 0.55, 0.8), (0.1, 0.8, 1.0), (0.35, 0.93, 1.05))), ("head<neck4", ((0.4, 0.94, 1.05), (0.66, 0.95, 1.05))),
        ("armL<hips", ((0.0, 0.3, -0.05), (0.32, 0.12, 0))), ("armR<hips", ((-0.28, 0.3, -0.08), (-0.66, 0.1, -0.15))), ("legL<hips", ((0.08, 0.3, -0.7), (0.42, 0.15, -0.73))), ("legR<hips", ((-0.2, 0.3, -0.75), (-0.35, 0.15, -1.05))),
        ("tail<hips", ((-0.02, 0.35, -0.75), (0.1, 0.35, -0.9), (0.36, 0.38, -1.04))),
    )),
    "longneck": Beast(tris=15000, keep=r"Object_1[012]$", layers=True, least=9000, detail=2048, relief=0.03, bones=(
        ("hips", ((0, 0.42, 0.075), (0, 0.46, 0.225))), ("spine<hips", ((0, 0.46, 0.225), (0, 0.5, 0.415))), ("neck<spine", ((0.0, 0.54, 0.445), (0.02, 0.68, 0.595), (0.04, 0.83, 0.775), (0.055, 0.92, 0.895))), ("head<neck3", ((0.06, 0.95, 0.915), (0.07, 0.91, 1.035))),
        ("tail<hips", ((-0.005, 0.4, -0.025), (-0.02, 0.28, -0.245), (-0.03, 0.17, -0.575), (-0.05, 0.06, -1.025))), ("arm*<spine", ((0.09, 0.42, 0.365), (0.105, 0.29, 0.345), (0.11, 0.211, 0.427), (0.115, 0.151, 0.463), (0.115, 0.15, 0.5))),
        ("legL<hips", ((0.09, 0.4, 0.125), (0.09, 0.24, 0.205), (0.1, 0.06, 0.215), (0.1, 0.02, 0.26))), ("legR<hips", ((-0.09, 0.4, 0.075), (-0.09, 0.22, 0.065), (-0.11, 0.06, 0.02), (-0.11, 0.02, 0.07))),
    ), pose=(("hips", (17, 0, 0)), ("legL", (-17, 0, 0)), ("legR", (-17, 0, 0)), ("armL", (-6, 0, 0)), ("armR", (-6, 0, 0)), ("armL2", (20, 0, 0)), ("armR2", (20, 0, 0)), ("neck", (-24, 0, 0)), ("neck2", (-10, 0, 0)), ("head", (26, 0, 0)), ("tail", (-6, 12, 0)), ("tail2", (0, 26, 0)), ("tail3", (4, 40, 0)))),
    "snail": Beast(tris=9000, detail=4096, relief=0.03, bones=(("hips", ((0, 0.2, -0.5), (0, 0.2, 0.1))), ("head<hips", ((0, 0.3, 0.6), (0, 0.25, 0.98))), ("stalk*<head", ((0.1, 0.42, 0.92), (0.22, 0.88, 1.08))))),
    "suitcase": Beast(tris=5000, drop=r"\.001", detail=2048, relief=0.01, split=0.1, hard=40),
    "scooter": Beast(tris=16000, turn=-90, keep="Object_[23]$", detail=4096, relief=0.01, hard=40, split=0.05),
    "spacesuit": Beast(tris=20000, keep="Backpack|Helmet_1_Mat|GLASS|Astronaut_Body", detail=2048, relief=0.02, bones=(
        ("hips", ((0, 0.5, 0), (0, 0.42, 0))), ("spine<hips", ((0, 0.5, 0), (0, 0.78, 0))), ("head<spine", ((0, 0.82, 0.03), (0, 0.97, 0.06))),
        ("arm*<spine", ((0.15, 0.76, -0.02), (0.2, 0.65, 0.0), (0.27, 0.54, 0.12))), ("leg*<hips", ((0.06, 0.5, 0), (0.09, 0.33, 0.14), (0.1, 0.12, -0.03), (0.1, 0.02, 0.1))),
    ), pose=both(("leg*", (32, 0, 0)), ("leg*2", (-66, 0, 0)), ("leg*3", (6, 0, 0)))),
    "digger": Beast(tris=26000, keep=r"Object_[234]$", detail=4096, relief=0.012),
    "dumptruck": Beast(tris=24000, turn=90, detail=4096, relief=0.012),
    "police-car": Beast(tris=30000, turn=90, drop="Anthena|Engine_bay|inner|Inner|Doorcard|SUSPENSION|suspension|Sweepers", detail=4096, relief=0.012, split=0.03, hard=38),
    "balloon": Beast(tris=16000, detail=2048, relief=0.03),
    "bear-sit": Beast(**BEAR, pose=both(("jaw", (-36, 0, 0)), ("spine", (8, 0, 0)), ("head", (4, 0, 0)), ("arm*", (0, 0, -34)), ("arm*2", (-46, 0, -10)), ("arm*3", (16, 0, 0)), ("leg*", (-84, 0, 14)), ("leg*2", (74, 0, 0)), ("leg*3", (-46, 0, 0)))),
    # On a scooter: its paws are on the handlebars, and its feet on the board.
    "bear-ride": Beast(**BEAR, pose=both(("hips", (25, 0, 0)), ("neck", (2, 0, 0)), ("head", (-24, 0, 0)), ("jaw", (-36, 0, 0)), ("arm*", (-18, 13, -41)), ("arm*2", (-13, 28, -29)), ("arm*3", (-27, 0, 8)), ("leg*", (-52, 0, -8)), ("leg*2", (7, 0, 0)), ("leg*3", (20, 0, 0)))),
    # Its skin is taken on all fours, because that is how it gets about.
    "bear-four": Beast(**BEAR, pose=both(
        ("hips", (84, 0, 0)), ("neck", (-24, 0, 0)), ("head", (-50, 0, 0)), ("jaw", (-36, 0, 0)), ("arm*", (0, 0, -84)), ("arm*", (-36, 0, 0)), ("arm*2", (0, 0, 14)), ("arm*3", (-112, 0, 0)),
        ("leg*", (-84, 0, 0)),
    )),
    "trex": Beast(tris=15000, detail=2048, relief=0.03, tail="tail", against="hips|spine|neck|head|jaw", bones=(
        ("hips", ((0, 0.78, -0.3), (0, 0.78, 0.1))), ("spine<hips", ((0, 0.78, 0.1), (0, 0.74, 0.55))), ("neck<spine", ((0, 0.74, 0.65), (0, 0.8, 0.9))), ("head<neck", ((0, 0.82, 0.98), (0, 0.8, 1.42))), ("jaw<head", ((0, 0.7, 1.06), (0, 0.52, 1.34))),
        ("tail<hips", ((0, 0.76, -0.4), (0, 0.8, -0.75), (0, 0.86, -1.1), (0, 0.95, -1.46))), ("arm*<spine", ((0.15, 0.62, 0.7), (0.17, 0.53, 0.82))),
        ("legL<hips", ((0.2, 0.66, 0.0), (0.24, 0.48, 0.2), (0.24, 0.2, 0.17), (0.25, 0.06, 0.27), (0.26, 0.03, 0.45))), ("legR<hips", ((-0.2, 0.66, -0.02), (-0.22, 0.44, 0.07), (-0.24, 0.22, -0.16), (-0.25, 0.06, -0.09), (-0.26, 0.03, 0.08))),
    )),
    "stegosaurus": Beast(tris=14000, detail=2048, relief=0.02, tail="tail", against="hips|neck|head", bones=(
        ("hips", ((0, 0.55, -0.25), (0, 0.54, 0.05))), ("spine<hips", ((0, 0.54, 0.05), (0, 0.48, 0.48))), ("neck<spine", ((0, 0.42, 0.55), (0, 0.42, 0.84))), ("head<neck", ((0, 0.42, 0.9), (0, 0.36, 1.12))), ("tail<hips", ((0, 0.5, -0.45), (0, 0.5, -0.68), (0, 0.5, -0.9), (0, 0.52, -1.15))),
        ("arm*<spine", ((0.18, 0.38, 0.345), (0.2, 0.22, 0.275), (0.2, 0.09, 0.295), (0.2, 0.04, 0.315), (0.2, 0.02, 0.385))), ("leg*<hips", ((0.18, 0.46, -0.105), (0.2, 0.26, -0.125), (0.2, 0.05, -0.155), (0.2, 0.02, -0.085))),
    )),
    "butterfly": Beast(tris=14000, detail=2048, relief=0.05),
    "turtle": Beast(tris=13000, keep=r"Object_[234]$", detail=2048, relief=0.05, against="hips|neck|head", bones=(
        ("hips", ((0, 0.4, -1.2), (0, 0.42, 0.8))), ("neck<hips", ((0, 0.45, 0.95), (0, 0.6, 1.3))), ("head<neck", ((0, 0.76, 1.46), (0.02, 0.86, 1.76))),
        ("arm*<hips", ((0.86, 0.2, 0.86), (1.08, 0.14, 0.2))), ("leg*<hips", ((0.6, 0.3, -1.3), (0.76, 0.28, -1.58))),
    )),
    "crab": Beast(tris=9000, tip=9, relief=0.02), "seahorse": Beast(tris=9000, detail=2048, relief=0.02), "starfish": Beast(tris=5000, relief=0.03),
    "horse": Beast(tris=9500, keep="Horse", detail=2048, tail="tail", against="hips|spine|neck|head", bones=(
        ("hips", ((0, 0.68, -0.42), (0, 0.68, -0.1))), ("spine<hips", ((0, 0.66, -0.1), (0, 0.66, 0.2))), ("neck<spine", ((-0.01, 0.68, 0.24), (-0.015, 0.77, 0.34), (-0.02, 0.86, 0.44))), ("head<neck2", ((-0.02, 0.91, 0.47), (-0.02, 0.73, 0.62))),
        ("tail<hips", ((0.01, 0.74, -0.5), (0.02, 0.64, -0.58), (0.02, 0.55, -0.61), (0.02, 0.42, -0.64))), ("blade*<spine", ((0.05, 0.74, 0.1), (0.065, 0.58, 0.26))),
        ("armL<bladeL", ((0.06, 0.58, 0.26), (0.07, 0.48, 0.18), (0.08, 0.27, 0.21), (0.09, 0.12, 0.05), (0.09, 0.06, -0.02))), ("armR<bladeR", ((-0.08, 0.58, 0.26), (-0.08, 0.47, 0.15), (-0.08, 0.28, 0.15), (-0.06, 0.1, 0.17), (-0.06, 0.02, 0.24))),
        ("legL<hips", ((0.1, 0.63, -0.4), (0.1, 0.47, -0.24), (0.1, 0.26, -0.28), (0.09, 0.1, -0.16), (0.09, 0.02, -0.09))), ("legR<hips", ((-0.07, 0.63, -0.44), (-0.07, 0.45, -0.39), (-0.06, 0.27, -0.58), (-0.06, 0.08, -0.58), (-0.06, 0.02, -0.51))),
    )),
    "hen": Beast(**HEN, tris=11000, detail=2048), "penguin": Beast(**PENGUIN, tris=9000, detail=2048), "flamingo": Beast(**FLAMINGO, tris=9000),
    "owl": Beast(tris=10000, floor=0.475, detail=2048, against="hips|neck|head", pose=(("hips", (-34, 0, 0)), ("neck", (12, 0, 0)), ("head", (20, 0, 0)), ("tail", (8, 0, 0))), eye=(-0.004, 0.903, 0.43, 0.024, "head"), bones=(
        ("hips", ((-0.1, 0.58, -0.12), (-0.1, 0.76, 0.16))), ("neck<hips", ((-0.08, 0.8, 0.22), (-0.06, 0.87, 0.32))), ("head<neck", ((-0.05, 0.88, 0.34), (-0.05, 0.9, 0.48))), ("tail<hips", ((-0.2, 0.62, -0.28), (-0.26, 0.56, -0.4))),
        ("wingL<hips", ((0.07, 0.76, 0.12), (0.0, 0.6, -0.26))), ("wingR<hips", ((-0.32, 0.76, 0.12), (-0.34, 0.58, -0.28))), ("legL<hips", ((-0.02, 0.56, 0.04), (0.0, 0.48, 0.08))), ("legR<hips", ((-0.14, 0.56, 0.04), (-0.14, 0.48, 0.08))),
    )),
    "crow": Beast(tris=9000, turn=-60, floor=0.31, slope=-0.12, detail=2048, against="hips|neck|head", bones=(
        ("hips", ((0, 0.72, -0.3), (0, 0.8, 0.32))), ("neck<hips", ((-0.06, 0.82, 0.48), (-0.1, 0.82, 0.64))), ("head<neck", ((-0.12, 0.81, 0.72), (-0.13, 0.6, 0.83))), ("tail<hips", ((0, 0.6, -0.56), (0, 0.52, -0.82))),
        ("wingL<hips", ((0.21, 0.8, 0.22), (0.2, 0.66, -0.7))), ("wingR<hips", ((-0.23, 0.8, 0.22), (-0.2, 0.66, -0.7))), ("legL<hips", ((0.14, 0.68, -0.08), (0.15, 0.58, 0.06), (0.16, 0.46, 0.0), (0.17, 0.325, 0.02), (0.17, 0.31, 0.1))), ("legR<hips", ((-0.07, 0.68, -0.08), (-0.08, 0.58, 0.06), (-0.08, 0.46, 0.0), (-0.08, 0.32, 0.02), (-0.08, 0.31, 0.1))),
    )),
    "dog-stand": Beast(**DOG, pose=(DOG_SHUT,)),
    "dog-sit": Beast(tip=-48, **DOG, pose=(DOG_SHUT, *both(
        ("*_shoulder_jnt.*", (50, 0, 0)), ("*_elbow_jnt.*", (0, 0, 0)), ("*_hip_jnt.*", (-44, 0, 14)), ("*_knee_jnt.*", (98, 0, 0)), ("*_ankle_jnt.*", (-100, 0, 0)), ("*_foot_jnt.*", (94, 0, 0)),
        ("neck_base_jnt.*", (12, 0, 0)), ("neck_mid_jnt.*", (14, 0, 0)), ("head_jnt.*", (22, 0, 0)), ("tail_1_jnt.*", (34, 8, 0)), ("tail_3_jnt.*", (6, 24, 0)), ("tail_5_jnt.*", (0, 26, 0)),
    ))),
    "dog-leap": Beast(tip=-44, **DOG, pose=(DOG_SHUT, *both(
        ("*_shoulder_jnt.*", (-46, 0, 4)), ("*_elbow_jnt.*", (-22, 0, 0)), ("*_wrist_jnt.*", (40, 0, 0)), ("*_hip_jnt.*", (62, 0, 6)), ("*_knee_jnt.*", (16, 0, 0)), ("*_ankle_jnt.*", (26, 0, 0)), ("*_foot_jnt.*", (20, 0, 0)),
        ("neck_base_jnt.*", (-4, 0, 0)), ("head_jnt.*", (6, 0, 0)), ("tail_1_jnt.*", (26, 0, 0)),
    ))),
    "dog-lie": Beast(**DOG, pose=(DOG_SHUT, *both(
        ("*_shoulder_jnt.*", (34, 0, 6)), ("*_elbow_jnt.*", (-124, 0, 0)), ("*_wrist_jnt.*", (14, 0, 0)), ("*_hand_jnt.*", (72, 0, 0)), ("*_hip_jnt.*", (-72, 0, 18)), ("*_knee_jnt.*", (82, 0, 0)), ("*_ankle_jnt.*", (-100, 0, 0)), ("*_foot_jnt.*", (90, 0, 0)),
        ("neck_base_jnt.*", (14, 0, 0)), ("neck_mid_jnt.*", (10, 0, 0)), ("head_jnt.*", (-10, 0, 0)), ("tail_1_jnt.*", (-30, 8, 0)), ("tail_3_jnt.*", (16, 20, 0)), ("tail_5_jnt.*", (10, 24, 0)),
    ))),
    "dog-stalk": Beast(**DOG, pose=(DOG_SHUT, *both(
        ("neck_base_jnt.*", (22, 0, 0)), ("neck_mid_jnt.*", (14, 0, 0)), ("head_jnt.*", (-26, 0, 0)), ("L_shoulder_jnt.*", (-22, 0, 0)), ("R_shoulder_jnt.*", (20, 0, 0)), ("L_hip_jnt.*", (20, 0, 0)), ("R_hip_jnt.*", (-18, 0, 0)), ("tail_1_jnt.*", (-26, 0, 0)),
    ))),
    "hare-stand": Beast(**HARE, pose=both(*HARE_EARS)),
    "hare-sit": Beast(**HARE, pose=both(
        ("spine", (-44, 0, 0)), (r"thigh\.*", (2, 0, 6)), (r"shin\.*", (52, 0, 0)), (r"foot\.*", (-6, 0, 0)), (r"upper_arm\.*", (12, 0, 0)), (r"forearm\.*", (-34, 0, 0)), (r"hand\.*", (52, 0, 0)),
        (r"spine\.003", (4, 0, 0)), (r"spine\.005", (14, 0, 0)), (r"spine\.006", (22, 0, 0)), (r"tail\.001", (30, 0, 0)), *HARE_EARS,
    )),
    "hare-run": Beast(**HARE, pose=both(
        ("spine", (-6, 0, 0)), (r"thigh\.*", (46, 0, 4)), (r"shin\.*", (16, 0, 0)), (r"foot\.*", (48, 0, 0)), (r"upper_arm\.*", (-62, 0, 0)), (r"forearm\.*", (-8, 0, 0)), (r"hand\.*", (34, 0, 0)),
        (r"spine\.005", (-8, 0, 0)), (r"spine\.006", (12, 0, 0)), (r"tail\.001", (-30, 0, 0)), *HARE_EARS, ("Bone", (-62, 0, 0)), (r"Bone\.002", (-62, 0, 0)),
    )),
    "hare-nap": Beast(**HARE, pose=both(
        (r"thigh\.*", (-68, 0, 10)), (r"shin\.*", (112, 0, 0)), (r"foot\.*", (-44, 0, 0)), (r"upper_arm\.*", (58, 0, 0)), (r"forearm\.*", (-140, 0, 0)), (r"hand\.*", (64, 0, 0)),
        (r"spine\.004", (12, 0, 0)), (r"spine\.005", (14, 0, 0)), (r"spine\.006", (6, 8, 0)), *HARE_EARS, ("Bone", (-104, 0, 0)), (r"Bone\.002", (-96, 0, 0)),
    )),
    "tortoise": Beast(**TORTOISE),
    "ladybird": Beast(tris=7000),
    "meerkat": Beast(**MEERKAT, tris=7000),
    # It was scanned as it keeps watch. To get anywhere it goes down on all fours.
    "meerkat-four": Beast(**MEERKAT, tris=7000, pose=both(
        ("hips", (76, 0, 0)), ("spine", (4, 0, 0)), ("neck", (-34, 0, 0)), ("head", (-44, 0, 0)), ("arm*", (-84, 0, 0)), ("arm*2", (34, 0, 0)), ("arm*3", (-46, 0, 0)),
        ("leg*", (-92, 0, 0)), ("leg*2", (52, 0, 0)), ("leg*3", (-58, 0, 0)), ("leg*4", (22, 0, 0)), ("tail", (-46, 0, 0)), ("tail2", (-16, 0, 0)), ("tail3", (-10, 0, 0)),
    )),
    "mouse-stand": Beast(**MOUSE, tris=7000),
    "mouse-run": Beast(**MOUSE, tris=7000, pose=both(("tail", (6, 10, 0)), ("tail3", (-4, -16, 0)), ("tail4", (0, -20, 0)), ("tail5", (0, -20, 0)))),
    "mouse-beg": Beast(**MOUSE, tris=7000, pose=BEG),
    "lion-roar": Beast(tip=90, **LIONESS, pose=(("Pescoco1", (-6, 0, 0)), ("Pescoco3", (4, 0, 0)), ("Maxilar", (6, 0, 0)))),
    "lion-stand": Beast(tip=90, **LIONESS, pose=(SHUT,)),
    "lion-sleep": Beast(tip=90, **LIONESS, pose=(SHUT, *DOWN, ("Pescoco1", (26, 0, 0)), ("Pescoco2", (16, 0, 0)), ("Pescoco3", (0, 10, 0)), ("Cabeca", (-36, 12, 0)))),
    "lion-lie": Beast(tip=90, **LIONESS, pose=(CALM, *DOWN, ("Pescoco1", (-20, 0, 0)), ("Pescoco2", (-10, 0, 0)), ("Pescoco3", (12, 0, 0)), ("Cabeca", (14, 0, 0)))),
    "cat-sit": Beast(tip=42, tris=9000, **LIONESS, pose=(("Maxilar", (-27, 0, 0)), *both(
        (r"Braco\.*", (46, 0, 0)), (r"Antebraco\.*", (4, 0, 0)), (r"Femur\.*", (-48, 0, 16)), (r"Canela\.*", (100, 0, 0)), (r"Metatarso\.*", (-104, 0, 0)), (r"Pe\.*", (98, 0, 0)),
        ("Pescoco1", (0, 0, 0)), ("Pescoco2", (4, 0, 0)), ("Pescoco3", (18, 0, 0)), ("Cabeca", (26, 0, 0)),
        ("Rabo1", (52, 14, 0)), ("Rabo2", (28, 24, 0)), ("Rabo3", (10, 30, 0)), ("Rabo4", (4, 32, 0)), ("Rabo5", (0, 32, 0)), ("Rabo6", (0, 30, 0)), ("Rabo7", (-6, 26, 0)), ("Rabo8", (-8, 24, 0)),
    ))),
    "cat-stand": Beast(tip=90, tris=9000, **LIONESS, pose=(("Maxilar", (-27, 0, 0)),)),
    "tiger": Beast(tip=90, tris=16000, **LIONESS, pose=(("Maxilar", (-14, 0, 0)),)),
    "tiger-stand": Beast(tip=90, tris=16000, **LIONESS, pose=(("Maxilar", (-14, 0, 0)), ("Pescoco1", (6, 0, 0)), ("Cabeca", (-4, 0, 0)), *both((r"Braco\.*", (0, 0, 0))), (r"Braco\.L", (-14, 0, 0)), (r"Braco\.R", (12, 0, 0)), (r"Femur\.L", (12, 0, 0)), (r"Femur\.R", (-10, 0, 0)))),
    "lion-sit": Beast(tip=42, **LIONESS, pose=(CALM, *both(
        (r"Braco\.*", (46, 0, 0)), (r"Antebraco\.*", (4, 0, 0)),
        (r"Femur\.*", (-48, 0, 16)), (r"Canela\.*", (100, 0, 0)), (r"Metatarso\.*", (-104, 0, 0)), (r"Pe\.*", (98, 0, 0)),
        ("Pescoco1", (12, 0, 0)), ("Pescoco2", (10, 0, 0)), ("Pescoco3", (12, 0, 0)), ("Cabeca", (14, 0, 0)),
        ("Rabo1", (52, 10, 0)), ("Rabo2", (28, 14, 0)), ("Rabo3", (10, 18, 0)), ("Rabo4", (4, 22, 0)), ("Rabo5", (0, 24, 0)), ("Rabo6", (0, 24, 0)), ("Rabo7", (-6, 24, 0)), ("Rabo8", (-8, 24, 0)),
    ))),
}
