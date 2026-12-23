"""Write art/prompts/*.txt, one self-contained art order per book, from the lists below.

The sheet lists here are also what tools/build_art.py uses to name each cut-out.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import orders_more as more  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "art" / "raw"

# file -> [(sprite, what it is, resting pose, tapped pose), ...] left to right
SHEETS: dict[str, list[tuple[str, str, str, str]]] = {
    "chars-sun-1": [
        ("rooster", "a rooster", "standing calm", "crowing, head thrown back"),
        ("cow", "a brown and cream cow", "standing calm", "mooing, mouth wide open"),
        ("pig", "a pink pig", "standing calm", "oinking, mouth wide open"),
    ],
    "chars-sun-2": [
        ("sheep", "a fluffy cream sheep", "standing calm", "baaing, mouth wide open"),
        ("horse", "a chestnut horse with a dark mane", "standing calm", "neighing, head tossed up, mouth open"),
        ("dog", "a scruffy brown and white puppy", "sitting, tail down", "barking happily, one paw up"),
    ],
    "chars-sun-3": [
        ("duck", "a white duck with an orange beak", "standing calm", "quacking, wings spread"),
        ("hen", "a plump speckled russet hen", "standing calm", "clucking, wings out"),
        ("cat", "a ginger tabby cat", "sitting, tail curled", "meowing, mouth open, tail up"),
    ],
    "chars-sun-4": [
        ("sun-sleepy", "a round golden sun with paper rays and a face, wearing a blue striped nightcap", "fast asleep, eyes closed", "snoring, eyes closed, mouth in a round O"),
        ("sun-peek", "the same golden sun, nightcap slipping off", "one eye open, one eye closed", "both eyes squeezed shut in a huge yawn"),
        ("sun-awake", "the same golden sun without the nightcap, bigger rays", "beaming, eyes open", "laughing with joy, mouth wide open, arms made of rays thrown up"),
    ],
    "chars-sea-1": [
        ("whale", "a big round blue whale with a pale belly", "smiling, mouth closed", "mouth open, a tall fountain of paper water from the blowhole"),
        ("turtle", "a green sea turtle with a patterned shell", "swimming, flippers down", "swimming, flippers up, laughing"),
        ("crab", "a tomato red crab", "claws down", "claws raised and open, dancing"),
    ],
    "chars-sea-2": [
        ("jellyfish", "a pale coral pink jellyfish with ribbon tentacles and a face", "tentacles hanging straight", "tentacles curled up, bell glowing yellow, laughing"),
        ("fish", "a small orange and white striped fish", "mouth closed", "mouth open, leaping, tail bent"),
        ("octopus", "a violet octopus", "arms down", "waving four arms, mouth open"),
    ],
    "chars-sea-3": [
        ("starfish", "a chubby yellow starfish with a face", "smiling", "winking and laughing, arms stretched"),
        ("clam", "a scalloped lilac clam shell with a face", "shell closed", "shell wide open showing one big white pearl"),
        ("seahorse", "a teal seahorse with orange fins", "tail curled tight", "tail uncurled, mouth open"),
    ],
    "chars-sea-4": [
        ("chest", "a wooden treasure chest with gold bands", "lid shut", "lid wide open, overflowing with gold coins and jewels"),
        ("dolphin", "a silver blue dolphin", "swimming level", "leaping in an arc, mouth open"),
        ("pufferfish", "a yellow spotted pufferfish", "small and flat", "puffed up into a big round spiky ball, surprised face, clearly larger"),
    ],
    "chars-coco-1": [
        ("coco", "a baby chameleon with a curly tail, round eyes and a small crest, painted entirely in very pale grey and white paper with no other body colour, black pupils and pink cheeks", "standing on four feet, tail curled", "mouth open in delight, long pink tongue out"),
        ("coco-rainbow", "the very same baby chameleon with bold rainbow stripes from head to tail in red, orange, yellow, green, blue and purple", "standing on four feet, tail curled", "jumping for joy, mouth wide open"),
        ("frog-green", "a bright green frog", "sitting", "leaping, legs stretched, mouth open"),
    ],
    "chars-coco-2": [
        ("strawberry", "a big red strawberry with a friendly face, little arms and feet", "smiling", "laughing, arms up"),
        ("sunflower", "a tall yellow sunflower with a friendly face, stem and leaves", "smiling", "laughing, leaves raised like arms"),
        ("blueberries", "a bunch of three blue blueberries with faces and a leaf", "smiling", "all three laughing"),
    ],
    "chars-coco-3": [
        ("orange", "a round orange fruit with a friendly face, little arms and feet and a leaf", "smiling", "laughing, arms up"),
        ("pear", "a green pear with a friendly face, little arms and feet", "smiling", "laughing, arms up"),
        ("grapes", "a bunch of purple grapes with one friendly face, little arms and feet", "smiling", "laughing, arms up"),
    ],
    "chars-coco-4": [
        ("flamingo", "a soft rose pink flamingo", "standing on one leg", "wings spread, beak open"),
        ("bluebird", "a small bright blue bird", "wings folded, flying level", "wings up, beak open, singing"),
        ("butterfly", "an orange butterfly with a smiling face", "wings open wide", "wings folded upwards"),
    ],
    "chars-bus-1": [
        ("bus", "a red double-decker bus seen from the side, driving to the right, with a friendly face on the front and small animal passengers in the windows", "smiling", "honking, mouth wide open, wheels off the ground"),
        ("train", "a green steam engine pulling one yellow carriage, seen from the side, heading right, with a friendly face", "smiling", "whistling, big puffs of paper steam from the funnel"),
        ("fire-engine", "a red fire engine with a silver ladder, seen from the side, heading right, with a friendly face", "ladder down, smiling", "ladder raised, blue lights flashing, mouth open"),
    ],
    "chars-bus-2": [
        ("digger", "a yellow excavator with a friendly face", "bucket on the ground", "bucket raised high, full of earth, mouth open"),
        ("dumptruck", "an orange dump truck with a friendly face", "bed level and full of rocks", "bed tipped up, rocks tumbling out, laughing"),
        ("mixer", "a turquoise cement mixer truck with a striped drum and a friendly face", "smiling", "laughing, drum tilted, swirl lines on the drum"),
    ],
    "chars-bus-3": [
        ("helicopter", "a small teal helicopter with a friendly face", "blades still, smiling", "blades blurred, tilted forwards, mouth open"),
        ("plane", "a white and red propeller plane with a friendly face, heading right", "smiling", "climbing, mouth open, small paper cloud trail"),
        ("balloon", "a hot-air balloon with bold red, yellow and blue stripes, a face on the balloon and a mouse in the basket", "smiling", "laughing, mouse waving both arms, flame lit"),
    ],
    "chars-bus-4": [
        ("bunny-traveller", "a grey bunny in a yellow raincoat with a small brown suitcase", "standing", "jumping, waving one arm, mouth open"),
        ("traffic-light", "a dark green traffic light on a post with little feet and a smile", "red lamp lit", "green lamp lit, laughing"),
        ("sailboat", "a small wooden sailing boat with a striped orange sail and a duck captain", "smiling", "tilted by the wind, duck waving, beak open"),
    ],
    "chars-bus-5": [
        ("bear-scooter", "a brown bear in a blue helmet riding a yellow kick scooter, heading right", "smiling", "one leg out behind, mouth open, scarf flying"),
        ("police-car", "a white and blue police car seen from the side, heading right, with a friendly face", "smiling", "lights flashing, mouth open"),
        ("chick", "a round fluffy yellow baby chick", "standing", "cheeping, tiny wings up, beak wide open"),
    ],
    "chars-night-1": [
        ("owl", "a round brown owl", "awake, big open eyes", "fast asleep, eyes closed, head sunk into feathers"),
        ("fox", "a small orange fox", "sitting awake", "curled up asleep, tail over nose"),
        ("rabbit", "a soft grey bunny", "sitting awake, ears up", "asleep lying down, ears flopped, hugging a leaf blanket"),
    ],
    "chars-night-2": [
        ("mouse", "a tiny brown mouse", "standing awake", "asleep, curled in half a walnut shell"),
        ("hedgehog", "a hedgehog", "standing awake", "asleep, curled into a ball, small smile"),
        ("bear", "a big brown bear", "sitting awake", "asleep sitting up, head on paws, mouth slightly open"),
    ],
    "chars-night-3": [
        ("raccoon", "a grey raccoon with a striped tail", "sitting awake", "asleep, hugging its own tail"),
        ("squirrel", "a red squirrel holding an acorn", "awake", "asleep, wrapped in its fluffy tail"),
        ("frog-sleepy", "a dark green frog on a lily pad", "awake, eyes open", "asleep, eyes closed, small smile"),
    ],
    "chars-night-4": [
        ("snail", "a snail with a swirly plum shell", "awake, eye stalks up", "asleep, tucked into its shell, only a sleepy face showing"),
        ("deer", "a young spotted deer with a fluffy white tail", "standing awake", "lying down asleep, legs folded, eyes closed"),
        ("moon", "a round cream full moon with a gentle face and rosy cheeks", "awake, smiling", "asleep, eyes closed, wearing a purple nightcap"),
    ],
}

# file -> (tall back layer, low front layer)
SCENES: dict[str, tuple[str, str]] = {
    "scene-sun-1": ("a dark blue night sky with stars and a crescent of cloud, sleeping red barn and silo in the middle, round trees at both ends", "a wooden fence with dark grass and sleepy daisies"),
    "scene-sun-2": ("a violet pre-dawn sky, a hen house on stilts on the left, rolling hills, a weathervane", "straw bales, tall grass and a feed bucket"),
    "scene-sun-3": ("a pink dawn sky, a wide green meadow hill with a windmill on the right", "a pond edge with reeds, buttercups and grass"),
    "scene-sun-4": ("an orange sunrise sky, a pigsty and an apple tree on the left, a hay barn on the right", "a muddy bank with a wooden trough, clover and grass"),
    "scene-sun-5": ("a bright yellow and sky blue morning with fluffy clouds, the red barn with doors open, bunting between two trees", "a white picket fence covered in sunflowers and poppies"),
    "scene-sea-1": ("a sunny turquoise sea horizon with big curling waves, small clouds and a tiny lighthouse on a rock on the left", "a row of rolling blue wave crests with white foam"),
    "scene-sea-2": ("clear shallow blue water with sun rays, tall kelp at both ends and rounded coral arches", "orange, yellow and pink corals with sea grass"),
    "scene-sea-3": ("warm teal water over sandy dunes, a sunken wooden ship on the right, a big rock arch on the left", "sand ripples with shells, pebbles and small sea plants"),
    "scene-sea-4": ("the deep dark indigo sea with a tall underwater mountain, glowing dots of plankton and giant kelp", "dark blue rocks with glowing turquoise sea anemones"),
    "scene-sea-5": ("a peach and gold sunset sky over the sea with big round clouds and a tropical island with palms on the right", "tall playful wave crests with splashes"),
    "scene-coco-1": ("a bright jungle wall of huge layered leaves, vines and two tall trees with a gap of pale sky", "big ferns, round leaves and small white flowers"),
    "scene-coco-2": ("a sunny garden with a rose hedge, a little greenhouse on the left and a blue sky with clouds", "tulips, daisies, strawberry leaves and a watering can"),
    "scene-coco-3": ("an orchard of fruit trees heavy with fruit against a warm yellow sky, a ladder against one tree", "baskets, fallen leaves and leafy vines"),
    "scene-coco-4": ("a jungle river with a waterfall in the middle, mossy rocks and palms", "lily pads, reeds and pink water lilies"),
    "scene-coco-5": ("a huge seven-colour rainbow over jungle treetops with white clouds at both ends", "flowers in every colour of the rainbow with big leaves"),
    "scene-bus-1": ("a cheerful town street of tall narrow houses in yellow, blue, coral and mint, with awnings and a clock tower", "a pavement hedge with a bus stop sign without writing, flower boxes and a red post box"),
    "scene-bus-2": ("a stone arch railway bridge crossing the full width over a green valley, hills and clouds behind", "a river bank with reeds, bushes and ducks"),
    "scene-bus-3": ("a building site with a tall yellow crane, a half-built brick house and big piles of sand", "traffic cones, planks, pipes and mounds of earth"),
    "scene-bus-4": ("city buildings with many windows, a fire station with red doors on the left, a park with trees on the right", "a low brick wall with bushes, a fire hydrant and lamp posts"),
    "scene-bus-5": ("an orange sunset sky with pink clouds, a small airport control tower on the right and distant hills", "grass with runway lights, bushes and a windsock"),
    "scene-night-1": ("a dusky purple forest with tall round trees, a big hollow oak on the left and early stars", "ferns, toadstools and grass in dark blue green"),
    "scene-night-2": ("a violet twilight forest with a cosy burrow door in a mossy hill, lit round windows and stars", "clover, bluebells and small mushrooms"),
    "scene-night-3": ("a blue evening forest with a big rocky bear cave in the middle, pines at both ends and a starry sky", "berry bushes, stones and fallen leaves"),
    "scene-night-4": ("a deep blue night pond with willow branches hanging from both ends, stars and mist", "lily pads, cattails and small glowing flowers"),
    "scene-night-5": ("a very dark midnight blue forest clearing with a huge starry sky, soft clouds and quiet trees at both ends", "sleeping flowers, moss and tiny glowing fireflies"),
}

GROUNDS: dict[str, str] = {
    "ground-sun": "a farm meadow: soft greens with straw yellow patches and a pale winding path",
    "ground-sea": "a sandy sea floor: turquoise fading into pale sand with a few painted ripples",
    "ground-coco": "a jungle floor: fresh greens with scattered painted leaf shapes and moss",
    "ground-bus": "a town ground: a wide grey blue road running left to right across the middle, pale pavement and grass above and below",
    "ground-night": "a night forest floor: deep blue green moss with small pale dots of light",
}

COVERS: dict[str, str] = {
    "cover-sun": "the red rooster standing on a barn roof, calling to a sleepy golden sun in a blue striped nightcap behind the hills; marigold yellow sky",
    "cover-sea": "the big round blue whale leaping out of curling waves with a tall fountain, small orange fish around it; turquoise background",
    "cover-coco": "the baby chameleon with rainbow stripes and a curly tail sitting on a branch, big jungle leaves around; leaf green background",
    "cover-bus": "the red double-decker bus with a friendly face driving up a hill, animals waving from the windows, little town behind; sky blue background",
    "cover-night": "the round brown owl asleep on a branch beside a cream full moon, small sleeping fox below, stars; deep indigo background",
}

STYLE = (
    "Same handmade cut-paper collage style as the first rooster, cow and pig sheet: layered pieces of "
    "paper hand painted with gouache, visible dry brush strokes and pigment grain, slightly wobbly "
    "scissor-cut edges, small soft shadows between the layers, rounded friendly toddler shapes, big "
    "simple black dot eyes, rosy cheeks. No text, letters, numbers, labels or watermarks anywhere."
)


SHEETS |= more.SHEETS
SCENES |= more.SCENES
GROUNDS |= more.GROUNDS
COVERS |= more.COVERS

BOOKS = {
    "sun": "01-farm", "sea": "02-sea", "coco": "03-coco", "bus": "04-bus", "night": "05-forest",
    "hare": "06-tortoise-and-hare", "grapes": "07-fox-and-grapes", "wolf": "08-boy-who-cried-wolf",
    "lion": "09-lion-and-mouse", "wind": "10-wind-and-sun", "dino": "11-dinosaurs", "fire": "12-fire-engine",
    "space": "13-moon", "seed": "14-little-seed", "feel": "15-feelings",
}


def sheet_line(name: str) -> str:
    what = "; ".join(
        f"column {i}: {desc}, top row {rest}, bottom row {tapped}"
        for i, (_, desc, rest, tapped) in enumerate(SHEETS[name], 1)
    )
    return f"{name}.png: {what}."


def order(book: str) -> str:
    """Everything one book still needs, leaving out images already in art/raw."""
    def todo(names: dict) -> list[str]:
        return [n for n in names if f"-{book}" in n and not (RAW / f"{n}.png").exists()]

    sheets, scenes, grounds, covers = todo(SHEETS), todo(SCENES), todo(GROUNDS), todo(COVERS)
    wall = book == "sun" and not (RAW / "wall.png").exists()
    count = len(sheets) + len(scenes) + len(grounds) + len(covers) + wall
    lines = [
        f"Please make {count} images for my toddler pop-up book, one after another without stopping to ask me. Only generate "
        "images: do not post, share, send or schedule anything.",
        "",
        f"STYLE FOR EVERY IMAGE: {STYLE}",
        "",
        "CHARACTER SHEETS. Landscape 3:2, highest resolution. Six separate die-cut puppets, 3 columns and 2 rows, wide gaps, "
        "nothing touching or overlapping, nothing cropped. Each has a thin off-white paper border around its whole silhouette. "
        "The bottom row shows the very same three characters as the top row, same design and same size, in their second pose. "
        "Background perfectly flat pure #FF00FF, exactly RGB 255, 0, 255 in every background pixel, no shadow on it.",
        *map(sheet_line, sheets),
        "",
        "STAGE SCENERY. Landscape 3:2, highest resolution. Two separate long paper cut-outs, one above the other, each running "
        "the full width of the image from the left edge to the right edge, with a clear flat #FF00FF gap between them. The "
        "upper one is tall and fills the top 62 percent: a complete painted scene with its own sky, straight along the bottom, "
        "with a wavy scissor-cut outline along the top. The lower one is a low strip in the bottom 28 percent, straight along "
        "the bottom, with an uneven cut-out outline along the top. Thin off-white paper border on the cut outlines. No "
        "characters, people or animals unless named. Do not paint a sun or a moon in the sky, because I add those myself. "
        "Everything outside the two cut-outs is perfectly flat pure #FF00FF, exactly RGB 255, 0, 255, with no shadow on it.",
        *(f"{n}.png: upper: {SCENES[n][0]}. Lower: {SCENES[n][1]}." for n in scenes),
        "",
        "PAGE GROUND. Landscape 3:2, full bleed, seen straight from above, very simple and low contrast so that characters "
        "stand out on top. Painted gouache paper, no characters, no objects, no horizon, no border.",
        *(f"{n}.png: {GROUNDS[n]}." for n in grounds),
        "",
        "BOOK COVER. Portrait 4:5, full bleed, highest resolution. The characters fill the lower two thirds. Keep the top "
        "third a calm, nearly empty area of painted paper because I add the title myself.",
        *(f"{n}.png: {COVERS[n]}." for n in covers),
    ]
    if wall:
        lines += [
            "",
            "ROOM WALL. wall.png: square, full bleed, seamless on all sides: plain hand-painted paper in one soft coral pink, "
            "broad dry gouache brush strokes, very low contrast, nothing else.",
        ]
    lines += ["", "When you finish, give me all the images together in one zip file, using the file names above."]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    folder = ROOT / "art" / "prompts"
    folder.mkdir(parents=True, exist_ok=True)
    for book, title in BOOKS.items():
        text = order(book)
        if not text.startswith("Please make 0 "):
            (folder / f"{title}.txt").write_text(text)
