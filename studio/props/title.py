"""The letters of the title, for the top of the bookcase: cut from wood, painted, and worn at the edges."""
from clay import *  # noqa: F403
from lettering import Letters
from workshop import TOYS

ALPHABET = Letters()
MOUNT = Mat("#e8dcc4", rough=0.55, fuzz=0, stuff="wood")
#: The word, in the order the letters stand, and the colour of each.
TITLE = tuple(zip("Popalong", ("#a8301f", "#c8882a", "#2c7484", "#64467c", "#4c7440", "#c8882a", "#a8301f", "#2c3c64")))


def _letter(place: int, ch: str, hexed: str):
    def make() -> Model:
        m = Model(f"title-{place}", yaw=0)
        ALPHABET.cut(m.clay(k=0.004, detail=150, tris=3400, joint=0.01), ch, MOUNT, 0.07, 0.03, back=-0.055)
        ALPHABET.cut(m.clay(k=0.004, detail=150, tris=3400, joint=0.01), ch, Mat(hexed, rough=0.42, fuzz=0, stuff="wood"), 0.0, 0.03)
        m.traits["advance"] = round(ALPHABET.width(ch), 3)
        return m

    make.__name__ = f"title_{place}"
    return make


for number, (letter, colour) in enumerate(TITLE):
    TOYS[f"title-{number}"] = _letter(number, letter, colour)
