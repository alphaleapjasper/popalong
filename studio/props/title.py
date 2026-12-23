"""The letters of the title, for the top of the bookcase."""
from clay import *  # noqa: F403
from lettering import Letters
from workshop import TOYS

ALPHABET = Letters()
MOUNT = Mat("#fff8ea", rough=0.5, fuzz=0.2)
#: The word, in the order the letters stand, and the colour of each.
TITLE = tuple(zip("Popalong", ("#e2402f", "#f7a823", "#1fa9c2", "#8a55c8", "#55b04e", "#f7a823", "#e2402f", "#3f56b8")))


def _letter(place: int, ch: str, hexed: str):
    def make() -> Model:
        m = Model(f"title-{place}", yaw=0)
        ALPHABET.lump(m.clay(k=0.004, detail=92, tris=2200, joint=0.01), ch, MOUNT, True, back=-0.11)
        ALPHABET.lump(m.clay(k=0.004, detail=92, tris=3000, joint=0.01), ch, Mat(hexed, rough=0.28, fuzz=0.1), False)
        m.traits["advance"] = round(ALPHABET.width(ch), 3)
        return m

    make.__name__ = f"title_{place}"
    return make


for number, (letter, colour) in enumerate(TITLE):
    TOYS[f"title-{number}"] = _letter(number, letter, colour)
