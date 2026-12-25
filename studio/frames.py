"""The skeletons of the real animals: the bones that the app can move, and which of an animal's own bones go with each. Animals
that go on four feet all have the same ones, down to the wrists, the hocks and the toes, so that one way of walking fits them all."""
from __future__ import annotations

from dataclasses import dataclass


def sided(*groups: tuple[str, str]) -> list[tuple[str, str]]:
    """The same bones for the left and the right: `*` stands for the side."""
    return [(name.replace("*", side), pattern.replace("*", side)) for side in "LR" for name, pattern in groups]


@dataclass(frozen=True)
class Frame:
    groups: list[tuple[str, str]]
    #: Where a bone starts, if that is not where the first of its own bones does.
    pivots: dict[str, str]


def quadruped(hips: str, loin: str, chest: str, neck: list[tuple[str, str]], fore: tuple[str, ...], hind: tuple[str, ...], tail: list[str], pivots: dict[str, str] | None = None, *, hoofed: bool = False) -> Frame:
    """`loin` is where the back bends. `fore` is the shoulder blade, the arm, the elbow, the wrist and the paw, `hind` the leg, the knee, the hock and the toe: what an animal does without is left empty."""
    front = ("legF*", "kneeF*") if hoofed else ("arm*", "elbow*")
    back = ("legB*", "kneeB*") if hoofed else ("leg*", "knee*")

    def chain(first: str, names: tuple[str, ...], patterns: tuple[str, ...]) -> list[tuple[str, str]]:
        out, above = [], first
        for name, pattern in zip(names, patterns, strict=True):
            if pattern:
                out.append((f"{above}.{name}", pattern))
                above = name
        return sided(*out)

    groups = [("body", ""), ("hips", hips), ("torso", "$^"), ("torso.ribs", chest), *neck]
    groups += chain("torso", ("blade*", *front, "wrist*", "paw*"), fore) + chain("hips", (*back, "hock*", "toe*"), hind)
    groups += [(f"{f'tail{i}' if i else 'hips'}.tail{i + 1}", pattern) for i, pattern in enumerate(tail)]
    return Frame(groups, {"hips": loin, "torso": loin, "ribs": loin, **(pivots or {})})


DOG = quadruped(
    "COG|pelvis|root|_leg_", "spine_1", "spine|chest|corrective|breathe",
    [("torso.neck", "neck_base|neck_fat"), ("neck.nape", "neck_"), ("nape.head", "head_jnt|nose|nostril|eye|brow|_lid|squint|upperlip|mouth_corner|whisker"), ("head.jaw", "jaw|tongue|lower_lip"), ("head.earL", "L_ear"), ("head.earR", "R_ear")],
    ("*_clavicle", "*_shoulder", "*_elbow", "*_wrist", "*_hand|*F_"), ("*_hip", "*_knee", "*_ankle", "*_foot|*B_"),
    ["tail_[12]_", "tail_[34]_", "tail_"], {"nape": "neck_mid"},
)
LION = quadruped(
    "Coluna[12]|root", "Coluna3", "Coluna",
    [("torso.neck", "Pescoco1"), ("neck.nape", "Pescoco[23]"), ("nape.head", "Cabeca"), ("head.jaw", "Maxilar"), ("head.earL", r"Orelha\.L"), ("head.earR", r"Orelha\.R")],
    (r"Clavicula\.*", r"Braco\.*", r"Antebraco\.*", r"Mao1\.*", r"Mao2\.*"), (r"Femur\.*", r"Canela\.*", r"Metatarso\.*", r"Pe\.*"),
    ["Rabo1(_|$)", "Rabo2_", "Rabo[34]_", "Rabo[56]_", "Rabo[78]_", "Rabo"],
)
HARE = quadruped(
    r"rootJoint|spine_|pelvis|spine\.001", r"spine\.002", r"spine\.00[23]|belly|Breast",
    [("torso.neck", r"spine\.004"), ("neck.nape", r"spine\.005"), ("nape.head", r"spine\.006|face"), ("head.earR", r"^Bone(_|\.001)"), ("head.earL", r"^Bone\.00[23]")],
    (r"shoulder\.*", r"upper_arm\.*", r"forearm\.*", "", r"(hand|f_toe)\.*"), (r"thigh\.*", r"shin\.*", r"foot\.*", r"r_toe\.*"), ["tail"],
)
#: The animals of Rocketbox, which all have the bones of a person.
BARN = quadruped(
    "Pelvis|Spine$", "Spine1$", "Spine|Helper", [("torso.neck", "Neck$"), ("neck.nape", "Neck"), ("nape.head", "Head|Eye"), ("head.jaw", "Mouth"), ("head.earL", "Ear L"), ("head.earR", "Ear R")],
    (" * Clavicle", " * UpperArm", " * Forearm", " * Hand", " * Finger"), (" * Thigh", " * Calf", " * Foot", " * Toe"), [], {"head": "Head$", "nape": "Neck1$"}, hoofed=True,
)
#: The same with a tail: a deer has none to speak of, and a sheep has only one bone in it.
TAILED = Frame([*BARN.groups, ("hips.tail1", "Tail1?$"), ("tail1.tail2", "Tail[23]$"), ("tail2.tail3", "Tail")], BARN.pivots)
DOCKED = Frame([*BARN.groups, ("hips.tail1", "Tail")], BARN.pivots)

#: Those whose skeleton the studio made: see the chains in studio/beasts.py.
OURS = quadruped(
    "hips", "spine", "spine", [("torso.neck", "neck"), ("neck.head", "head")],
    ("", "arm*$", "arm*2$", "arm*3$", "arm*4$"), ("leg*$", "leg*2$", "leg*3$", "leg*4$"), ["tail$", "tail2$", "tail"],
)
MOUSE = Frame([*OURS.groups[:-1], ("tail2.tail3", "tail3$"), ("tail3.tail4", "tail4$"), ("tail4.tail5", "tail5$")], OURS.pivots)
MEERKAT = Frame([(name, "spine|belly" if name == "torso.ribs" else pattern) for name, pattern in OURS.groups], OURS.pivots)
HORSE = quadruped(
    "hips", "spine", "spine", [("torso.neck", "neck$"), ("neck.nape", "neck2$"), ("nape.head", "head")],
    ("blade*$", "arm*$", "arm*2$", "arm*3$", "arm*4$"), ("leg*$", "leg*2$", "leg*3$", "leg*4$"), ["tail$", "tail2$", "tail"], hoofed=True,
)
#: A bear walks on the soles of its feet, as people do.
BEAR = quadruped(
    "hips", "spine", "spine", [("torso.neck", "neck"), ("neck.head", "head"), ("head.jaw", "jaw")],
    ("", "arm*$", "arm*2$", "", "arm*3$"), ("leg*$", "leg*2$", "", "leg*3$"), [],
)
#: Pillars rather than springs: an elephant has knees at both ends, and no hocks.
PILLARS = quadruped(
    "hips", "spine", "spine", [("torso.neck", "neck"), ("neck.head", "head")],
    ("", "arm*$", "arm*2$", "arm*3$", "arm*4$"), ("leg*$", "leg*2$", "", "leg*3$"), ["tail$", "tail2$", "tail"], hoofed=True,
)
ELEPHANT = Frame([g for g in PILLARS.groups if not g[0].endswith("tail3")] + [("head.trunk1", "trunk$"), ("trunk1.trunk2", "trunk2$"), ("trunk2.trunk3", "trunk"), ("head.earL", "earL"), ("head.earR", "earR")], PILLARS.pivots)


def two_legged(trunk: str, neck: list[tuple[str, str]], leg: tuple[str, ...], rest: list[tuple[str, str]], pivots: dict[str, str] | None = None) -> Frame:
    """Birds, and the dinosaurs they come from. The back does not bend: `hips` only holds the legs. `leg` is the leg, the knee, the hock and the toe."""
    first = pivots.get("trunk", trunk) if pivots else trunk
    parts, above = [], "hips"
    for name, pattern in zip(("leg*", "knee*", "hock*", "toe*"), leg, strict=True):
        if pattern:
            parts.append((f"{above}.{name}", pattern))
            above = name
    return Frame([("body", ""), ("hips", "$^"), ("hips.torso", trunk), *neck, *sided(*parts), *rest], {"hips": first, "torso": first, **{k: v for k, v in (pivots or {}).items() if k != "trunk"}})


NECK = [("torso.neck", "neck"), ("neck.head", "head")]
LEG = ("leg*$", "leg*2$", "leg*3$", "leg*4$")
WINGS = [("torso.wingL", "wingL"), ("torso.wingR", "wingR"), ("torso.tail1", "tail")]
BIRD = two_legged("hips", NECK, LEG, WINGS)
PENGUIN = two_legged("hips", NECK, ("leg*$", "leg*2$", "", "leg*3$"), WINGS)
OWL = Frame([g for g in BIRD.groups if "leg" not in g[0] and "knee" not in g[0] and "hock" not in g[0]] + sided(("hips.leg*", "leg*")), BIRD.pivots)
FLAMINGO = two_legged("hips", [("torso.neck", "neck$"), ("neck.nape", "neck[23]$"), ("nape.head", "head")], LEG, WINGS)
#: The birds of Rocketbox. Their folded wings are not for flying.
FARM_BIRD = two_legged(
    "Spine", [("torso.neck", "Neck"), ("neck.head", "Head"), ("head.jaw", "Mouth")], (" * Thigh", " * Calf", " * HorseLink", " * (Foot|Toe)"),
    [("torso.foldL", " L (Clavicle|UpperArm|Forearm|Hand|Finger)"), ("torso.foldR", " R (Clavicle|UpperArm|Forearm|Hand|Finger)"), ("torso.tail1", "Tail")], {"foldL": " L UpperArm", "foldR": " R UpperArm", "neck": "Neck$"},
)
#: A duck has one joint less in the leg, and calls them something else.
MALLARD = Frame([(name, pattern.replace("HorseLink", "Foot").replace("(Foot|Toe)", "Toe") if "Horse" in pattern or "Toe" in pattern else pattern) for name, pattern in FARM_BIRD.groups], FARM_BIRD.pivots)
REX = two_legged("hips|spine", [*NECK, ("head.jaw", "jaw"), ("torso.armL", "armL"), ("torso.armR", "armR")], LEG, [("torso.tail1", "tail$"), ("tail1.tail2", "tail2$"), ("tail2.tail3", "tail")])
FROG = Frame([
    ("body", ""), ("hips", "hips"), ("torso", "$^"), ("torso.ribs", "spine"), ("torso.head", "head"), ("head.jaw", "jaw"),
    *sided(("torso.arm*", "arm*$"), ("arm*.elbow*", "arm*2$"), ("elbow*.paw*", "arm*3$"), ("hips.leg*", "leg*$"), ("leg*.knee*", "leg*2$"), ("knee*.hock*", "leg*3$"), ("hock*.toe*", "leg*4$")),
], {"hips": "spine", "torso": "spine", "ribs": "spine"})
TORTOISE = Frame([
    ("body", ""), ("hips", "$^"), ("hips.torso", "shell"), ("torso.neck", "neck"), ("neck.head", "head"),
    *sided(("torso.legF*", "arm*$"), ("legF*.kneeF*", "arm*2$"), ("kneeF*.paw*", "arm*3$"), ("hips.legB*", "leg*$"), ("legB*.kneeB*", "leg*2$"), ("kneeB*.toe*", "leg*3$")),
], {"hips": "shell", "torso": "shell"})
