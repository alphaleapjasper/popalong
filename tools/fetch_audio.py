"""Download finished ElevenLabs generations into art/raw-audio, named from their prompts.

Usage: python3 tools/fetch_audio.py <status-result.json> [...]

Each argument is a saved creative_get_flow_run_status result. Download links in those files
expire after about two days, so the clips are kept locally and the links are not.
"""

from __future__ import annotations

import json
import logging
import subprocess
import sys
from pathlib import Path

log = logging.getLogger("fetch_audio")

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "art" / "raw-audio"
ALLOWED_HOST = "https://elevenlabsusercontent.com/"

# First distinctive words of each prompt -> file name.
NAMES: dict[str, str] = {
    "Single friendly cow moo": "cow",
    "Single sweet kitten": "cat",
    "Hen clucking": "hen",
    "Single rooster crow": "rooster",
    "Baby chick": "chick",
    "Small friendly puppy": "dog",
    "Duck quacking": "duck",
    "Pig oinking": "pig",
    "Single sheep": "sheep",
    "Single friendly horse": "horse",
    "Cute cartoon snore": "sun-snore",
    "Big sleepy cartoon yawn": "sun-yawn",
    "Gentle whale call": "whale",
    "Two soft flipper": "turtle",
    "Wooden castanets": "crab",
    "Small wooden chest": "chest",
    "Playful stream of round": "octopus",
    "Small fish jumps": "fish",
    "Happy dolphin": "dolphin",
    "Rubber balloon": "pufferfish",
    "Tiny cute lizard": "coco",
    "Small frog": "frog",
    "Funny flamingo": "flamingo",
    "Small songbird": "bluebird",
    "Friendly old bus horn": "bus",
    "Toy steam train": "train",
    "Small brass boat bell": "sailboat",
    "Bicycle bell": "scooter",
    "Toy excavator": "digger",
    "Dump truck bed": "dumptruck",
    "Cement mixer": "mixer",
    "Toy fire engine": "fire-engine",
    "Small toy helicopter": "helicopter",
    "Toy police car": "police-car",
    "Small propeller plane": "plane",
    "Hot air balloon burner": "balloon",
    "Soft owl hoot": "owl",
    "Tiny mouse": "mouse",
    "Small hedgehog": "hedgehog",
    "Friendly cartoon bear": "bear",
    "Tiny baby animal yawn": "small-yawn",
    "Thick cardboard book page": "page-turn",
    "Small group of young children": "cheer",
    "Children's storybook music, C major, 96": "music-sun",
    "Children's storybook music, C major, 88": "music-sea",
    "Children's storybook music, C major, 100": "music-coco",
    "Children's storybook music, C major, 112": "music-bus",
    "Lullaby, C major": "music-night",
    "Cosy playroom music": "music-shelf",
    "[warm, playful, reading slowly to a small child] Wake Up": "voice-sun",
    "[warm, playful, reading slowly to a small child] One, Two": "voice-sea",
    "[warm, playful, reading slowly to a small child] What Colour": "voice-coco",
    "[warm, playful, reading slowly to a small child] Beep Beep": "voice-bus",
    "[soft, gentle, sleepy": "voice-night",
    "[bright, encouraging, speaking": "voice-words",
    "Single bee buzzing": "bee",
    "Crow cawing": "crow",
    "Tiny lamb": "lamb",
    "Friendly cartoon wolf": "wolf",
    "Single big lion": "lion",
    "Deep jolly cartoon": "lion-laugh",
    "Meerkat": "meerkat",
    "Small happy elephant": "elephant",
    "Tyrannosaurus": "trex",
    "Plant-eating dinosaur": "triceratops",
    "Giant gentle animal": "brachiosaurus",
    "Pterosaur": "pteranodon",
    "Hollow low horn": "parasaurolophus",
    "Small cartoon volcano": "volcano",
    "Old brass fire station": "alarm",
    "Water gurgling": "pump",
    "Fire hose": "spray",
    "Rocket launch": "launch",
    "Toy spaceship": "rocket-fly",
    "Cute little robot": "robot",
    "Small electric buggy": "buggy",
    "Gentle rain": "rain",
    "One long playful gust": "wind",
    "Strong howling storm": "wind-big",
    "Young boy yawning": "boy-yawn",
    "Young boy surprised": "boy-help",
    "Woman puzzled": "baker",
    "Old man puzzled": "farmer",
    "Cartoon happy eating": "munch",
    "Grumpy cartoon": "hmph",
    "Man shivering": "brr",
    "Man relaxed": "aah",
    "Small group saying": "aww",
    "Slow calm breath": "breathe",
    "Few friendly people": "clap",
    "Big playful water splash": "splash",
    "Single cute cartoon animal sneeze": "sneeze",
    "Happy small kitten purring": "purr",
    "Single cartoon spring boing": "boing",
    "Storybook fable music": "music-hare",
    "Playful dinosaur stomp": "music-dino",
    "Gentle space adventure": "music-space",
    "[bright, encouraging, naming things for a small child] T-rex": "voice-names-1",
    "[bright, encouraging, naming things for a small child] The moon": "voice-names-2",
    "[warm, playful, reading slowly to a small child] The Tortoise": "voice-hare",
    "[warm, playful, reading slowly to a small child] The Fox": "voice-grapes",
    "[warm, playful, reading slowly to a small child] The Boy": "voice-wolf",
    "[warm, playful, reading slowly to a small child] The Lion": "voice-lion",
    "[warm, playful, reading slowly to a small child] The North": "voice-wind",
    "[warm, playful, reading slowly to a small child] Stomp": "voice-dino",
    "[warm, playful, reading slowly to a small child] How a Fire": "voice-fire",
    "[warm, playful, reading slowly to a small child] Zoom to": "voice-space",
    "[warm, playful, reading slowly to a small child] The Little": "voice-seed",
    "[warm, gentle, reading slowly to a small child] How Do You": "voice-feel",
}


def name_for(prompt: str) -> str | None:
    return next((name for start, name in NAMES.items() if prompt.startswith(start)), None)


def download(url: str, target: Path) -> None:
    if not url.startswith(ALLOWED_HOST):
        raise ValueError(f"Refusing to download from an unexpected host: {url[:60]}")
    # The system curl uses the macOS trust store, which a python.org build of Python does not.
    subprocess.run(
        ["curl", "--fail", "--silent", "--show-error", "--proto", "=https", "--output", str(target), "--", url],
        check=True,
        timeout=120,
    )


def main(paths: list[str]) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    saved = 0
    for path in paths:
        result = json.loads(Path(path).read_text())
        for clip in result.get("media", []):
            name = name_for(clip["prompt"])
            if name is None:
                log.warning(f"skipped, no name for: {clip['prompt'][:60]}")
                continue
            target = OUT / f"{name}.mp3"
            if not target.exists():
                download(clip["url"], target)
                saved += 1
            if clip.get("words"):
                (OUT / f"{name}.words.json").write_text(json.dumps(clip["words"], indent=1))
    have = {p.stem for p in OUT.glob("*.mp3")}
    log.info(f"saved {saved}, have {len(have)} of {len(NAMES)}; missing: {sorted(set(NAMES.values()) - have)}")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    main(sys.argv[1:])
