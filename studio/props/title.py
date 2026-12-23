"""The letters of the title, for the top of the bookcase: scraps of thick coloured paper on a pale mount."""
from clay import *  # noqa: F403
from lettering import Letters
from workshop import TOYS

ALPHABET = Letters()
MOUNT = Mat("#fffaf0", rough=0.8, fuzz=0.45)
#: The word, in the order the letters stand, and the colour of each.
TITLE = tuple(zip("Popalong", ("#d8402f", "#f2a92b", "#1f9fb5", "#7b4fb0", "#4f9d4a", "#f2a92b", "#d8402f", "#34407f")))


def _letter(place: int, ch: str, hexed: str):
    def make() -> Model:
        m = Model(f"title-{place}", yaw=0)
        ALPHABET.cut(m.clay(k=0.004, detail=150, tris=3400, joint=0.01), ch, MOUNT, 0.07, 0.03, back=-0.055)
        ALPHABET.cut(m.clay(k=0.004, detail=150, tris=3400, joint=0.01), ch, Mat(hexed, rough=0.8, fuzz=0.45), 0.0, 0.03)
        m.traits["advance"] = round(ALPHABET.width(ch), 3)
        return m

    make.__name__ = f"title_{place}"
    return make


for number, (letter, colour) in enumerate(TITLE):
    TOYS[f"title-{number}"] = _letter(number, letter, colour)
