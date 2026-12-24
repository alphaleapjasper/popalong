"""Turn art/raw-audio into the web audio in public/audio, plus src/data/voice.json word timings.

- effects: trim silence, even out loudness, fade the ends
- narration: slice each book's single take into a title and five pages, using word timings
- music: crossfade the end into the start so it loops without a seam
- musical effects (chimes, notes, boings): synthesised here in C major to match the music
"""

from __future__ import annotations

import json
import logging
import subprocess
from pathlib import Path

import numpy as np
from numpy.typing import NDArray

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "art" / "raw-audio"
OUT = ROOT / "public" / "audio"
VOICES = ROOT / "src" / "data" / "voice.json"
RATE = 44100
Audio = NDArray[np.float32]
# The narrator says "One!" twice in the word list. Only the second is wanted.
FIRST_ONE_ENDS = 1.0
# Quieter than this between words counts as silence.
SILENCE_DB = -46
log = logging.getLogger("build_audio")

BOOKS = ("sun", "sea", "coco", "bus", "night", "hare", "grapes", "wolf", "lion", "wind", "dino", "fire", "space", "seed", "feel")
WORDS = ("one", "two", "three", "four", "five", "red", "yellow", "blue", "orange", "green", "purple", "pink", "rainbow")
# Things named aloud when tapped, in the order they were recorded.
NAMES = (
    ("trex", "triceratops", "stegosaurus", "brachiosaurus", "ankylosaurus", "pteranodon", "plesiosaur", "parasaurolophus",
     "volcano", "egg", "baby", "pole", "bell", "boots", "engine", "siren", "tank", "hose", "ladder", "firefighter",
     "astronaut", "rocket", "robot", "blastoff", "earth", "satellite"),
    ("buggy", "alien", "saturn", "mars", "seed", "worm", "rain", "roots", "sun", "sprout", "stem", "water", "flower", "seeds",
     "happy", "sad", "hug", "angry", "breathe", "scared", "light", "loved", "calm", "brave"),
)
# Quieter effects for bedtime.
SOFT = {"purr", "breathe", "aww", "rain", "owl", "mouse", "hedgehog", "bear", "small-yawn", "sun-snore", "page-turn"}
# New effect -> (source clip, playback rate): variations on one recording.
VARIATIONS = {"fox": ("small-yawn", 1.0), "rabbit": ("small-yawn", 1.22), "raccoon": ("small-yawn", 0.84),
              "squirrel": ("small-yawn", 1.4), "deer": ("small-yawn", 0.72), "frog-soft": ("frog", 0.8),
              "lion-sad": ("lion", 1.3), "siren": ("police-car", 1.15), "baby-dino": ("triceratops", 1.7),
              "stegosaurus": ("triceratops", 0.82), "ankylosaurus": ("triceratops", 1.2), "rumble": ("volcano", 1.15),
              "breeze": ("wind", 1.35)}


def load(path: Path) -> Audio:
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-ac", "1", "-ar", str(RATE), "-f", "f32le", "-"],
                         check=True, capture_output=True).stdout
    return np.frombuffer(raw, dtype=np.float32).copy()


def save(audio: Audio, name: str, bitrate: str = "80k") -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(RATE), "-ac", "1", "-i", "-",
                    "-c:a", "libmp3lame", "-b:a", bitrate, str(OUT / f"{name}.mp3")],
                   check=True, input=np.clip(audio, -1, 1).astype(np.float32).tobytes())


def envelope(audio: Audio, window: float = 0.01) -> Audio:
    size = int(RATE * window)
    padded = np.pad(audio ** 2, (0, -len(audio) % size))
    return np.sqrt(padded.reshape(-1, size).mean(axis=1))


def trim(audio: Audio, floor_db: float = -38, lead: float = 0.01, tail: float = 0.08) -> Audio:
    level = envelope(audio)
    loud = np.flatnonzero(level > level.max() * 10 ** (floor_db / 20))
    if not len(loud):
        return audio
    size = int(RATE * 0.01)
    start = max(0, loud[0] * size - int(lead * RATE))
    return audio[start:(loud[-1] + 1) * size + int(tail * RATE)]


def fade(audio: Audio, attack: float = 0.004, release: float = 0.05) -> Audio:
    a, r = int(attack * RATE), min(int(release * RATE), len(audio))
    shape = np.ones(len(audio), dtype=np.float32)
    shape[:a] = np.linspace(0, 1, a)
    shape[-r:] *= np.linspace(1, 0, r)
    return audio * shape


def level(audio: Audio, target_db: float, ceiling: float = 0.89) -> Audio:
    """Match the loudness of the loudest stretch, then keep peaks under the ceiling."""
    active = np.sort(envelope(audio, 0.05))[::-1]
    rms = float(active[: max(1, len(active) // 3)].mean()) or 1e-6
    out = audio * (10 ** (target_db / 20) / rms)
    peak = float(np.abs(out).max())
    if peak > ceiling:  # soft clip only the stray peaks
        out = np.tanh(out / ceiling) * ceiling
    return out.astype(np.float32)


def resample(audio: Audio, rate: float) -> Audio:
    return np.interp(np.arange(0, len(audio) - 1, rate), np.arange(len(audio)), audio).astype(np.float32)


# --- musical effects -------------------------------------------------------------------------

def hz(note: str) -> float:
    names = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
    return 440.0 * 2 ** ((names[note[0]] + 12 * (int(note[-1]) + 1) - 69) / 12)


def mallet(freq: float, seconds: float = 0.9, bright: float = 1.0) -> Audio:
    """A soft xylophone or music-box note."""
    t = np.arange(int(seconds * RATE)) / RATE
    partials = ((1, 1, 5), (3.93, 0.28 * bright, 11), (9.2, 0.1 * bright, 24))
    return sum(a * np.sin(2 * np.pi * freq * m * t) * np.exp(-t * d) for m, a, d in partials).astype(np.float32)


def bell(freq: float, seconds: float = 1.8) -> Audio:
    t = np.arange(int(seconds * RATE)) / RATE
    partials = ((1, 1, 2.6), (2.0, 0.5, 3.6), (3.01, 0.22, 5), (4.2, 0.12, 8))
    return sum(a * np.sin(2 * np.pi * freq * m * t) * np.exp(-t * d) for m, a, d in partials).astype(np.float32)


def sequence(notes: list[tuple[float, Audio]]) -> Audio:
    total = max(int(at * RATE) + len(n) for at, n in notes)
    out = np.zeros(total, dtype=np.float32)
    for at, note in notes:
        start = int(at * RATE)
        out[start:start + len(note)] += note
    return out


def glide(f0: float, f1: float, seconds: float, wobble: float = 0, rate: float = 0) -> Audio:
    """A sliding tone: boings, pops and wobbles."""
    t = np.arange(int(seconds * RATE)) / RATE
    curve = f0 * (f1 / f0) ** (t / seconds) * (1 + wobble * np.sin(2 * np.pi * rate * t))
    phase = 2 * np.pi * np.cumsum(curve) / RATE
    tone = np.sin(phase) + 0.25 * np.sin(2 * phase)
    return (tone * np.exp(-t * 3.2 / seconds)).astype(np.float32)


def run(notes: str, gap: float, voice=mallet) -> Audio:
    return sequence([(i * gap, voice(hz(n))) for i, n in enumerate(notes.split())])


def musical() -> dict[str, Audio]:
    flutter = sequence([(i * 0.07, 0.8 ** i * mallet(hz(n), 0.4)) for i, n in enumerate("E6 G6 E6 G6 C7 G6".split())])
    return {
        "strawberry": run("C5 E5", 0.11), "sunflower": run("D5 G5", 0.11), "blueberries": run("E5 G5 C6", 0.09),
        "orange": run("G5 C5", 0.11), "pear": run("A5 E5", 0.11), "grapes": run("G4 C5 E5", 0.09),
        "butterfly": flutter, "coco-rainbow": run("C5 D5 E5 F5 G5 A5 B5 C6", 0.08, bell),
        "sun-hello": sequence([(i * 0.09, bell(hz(n))) for i, n in enumerate("C5 E5 G5 C6 E6".split())]),
        "starfish": run("E6 G6 C7", 0.09, bell), "clam": sequence([(0, glide(180, 620, 0.16)), (0.13, bell(hz("G6"), 1.2))]),
        "seahorse": glide(240, 520, 0.5, 0.18, 15), "jellyfish": glide(420, 300, 0.8, 0.12, 8),
        "bunny-hello": sequence([(0, glide(300, 640, 0.22)), (0.2, glide(340, 760, 0.26))]),
        "traffic-light": run("G5 C6", 0.16, bell), "moon": run("G5 E5 C5", 0.26, bell), "snail": run("E5 C5", 0.3, bell),
        "chime-1": bell(hz("C5")), "chime-2": bell(hz("E5")), "chime-3": bell(hz("G5")), "chime-4": bell(hz("A5")),
        "chime-5": bell(hz("C6")),
        "pop": glide(260, 760, 0.11), "tap": mallet(hz("G5"), 0.35), "sparkle": run("G6 C7 E7 G7", 0.06, bell),
        "found-all": run("C5 E5 G5 C6 G5 C6", 0.1, bell), "whoosh": whoosh(),
        "steps": sequence([(i * 0.3, knock(210 - 40 * (i % 2))) for i in range(4)]),
        "boots": sequence([(i * 0.14, knock(120 + 25 * (i % 2))) for i in range(5)]),
        "tortoise": run("C4 E4 G4", 0.2), "hare": sequence([(0, glide(300, 700, 0.18)), (0.18, glide(420, 980, 0.22))]),
        "mole": sequence([(0, glide(200, 520, 0.14)), (0.16, mallet(hz("G5"), 0.4))]),
        "zoom": sequence([(0, glide(240, 1300, 0.45)), (0.05, 0.5 * whoosh())]), "jump": glide(220, 880, 0.32),
        "bump": sequence([(0, glide(700, 180, 0.3)), (0.3, knock(80)), (0.48, 0.5 * knock(95))]),
        "boy-laugh": run("G5 E5 G5 E5 C6", 0.09), "tummy": glide(150, 95, 0.9, 0.3, 11), "whistle": whistle(), "slide": glide(1100, 260, 0.9, 0.03, 9),
        "ladder": sequence([(i * 0.09, mallet(hz(n), 0.35)) for i, n in enumerate("C4 D4 E4 F4 G4 A4 B4 C5 D5 E5".split())]),
        "helmet": sequence([(0, knock(320)), (0.12, mallet(hz("C6"), 0.4))]), "click": sequence([(0, knock(900)), (0.06, bell(hz("E6"), 0.9))]),
        "tap-light": bell(hz("C6"), 1.2), "planet": sequence([(i * 0.16, bell(hz(n), 1.9)) for i, n in enumerate("C5 G5 E6".split())]),
        "alien": sequence([(0, glide(500, 900, 0.25, 0.12, 18)), (0.24, glide(900, 420, 0.4, 0.12, 18))]),
        "bounce": sequence([(0, glide(180, 420, 0.2)), (0.26, 0.6 * glide(200, 460, 0.18)), (0.48, 0.35 * glide(220, 500, 0.15))]),
        "worm": glide(260, 340, 0.7, 0.22, 7), "grow-up": sequence([(i * 0.1, mallet(hz(n), 0.6)) for i, n in enumerate("C4 E4 G4 C5 E5 G5 C6".split())]),
        "egg": sequence([(0, crackle(0.12)), (0.2, crackle(0.2)), (0.42, glide(500, 1100, 0.16))]),
        "nibble": sequence([(i * 0.11, crackle(0.05)) for i in range(5)] + [(0.66, crackle(0.14)), (0.68, glide(900, 300, 0.2))]),
        "seeds": sequence([(i * 0.07, 0.8 * crackle(0.05)) for i in range(9)]), "pop-balloon": sequence([(0, 1.6 * crackle(0.09)), (0.08, run("C6 E6 G6", 0.05, bell))]),
        "sizzle": hiss(1.1), "pour": sequence([(i * 0.09, glide(420 + 60 * (i % 4), 700 + 80 * (i % 3), 0.1)) for i in range(12)]),
        "drink": sequence([(i * 0.17, glide(260, 520 + 40 * i, 0.13)) for i in range(5)]),
    }


def knock(freq: float) -> Audio:
    """A woodblock or a footstep."""
    t = np.arange(int(0.16 * RATE)) / RATE
    return ((np.sin(2 * np.pi * freq * t) + 0.4 * np.sin(2 * np.pi * freq * 2.7 * t)) * np.exp(-t * 34)).astype(np.float32)


def crackle(seconds: float) -> Audio:
    """A dry snap, for shells, ropes and seeds."""
    t = np.arange(int(seconds * RATE)) / RATE
    noise = np.random.default_rng(int(seconds * 1000)).normal(size=len(t))
    return (np.diff(noise, prepend=0) * np.exp(-t * 5 / seconds) * 0.6).astype(np.float32)


def hiss(seconds: float) -> Audio:
    """Steam from a fire that has just gone out."""
    t = np.arange(int(seconds * RATE)) / RATE
    noise = np.random.default_rng(3).normal(size=len(t))
    return (np.diff(noise, prepend=0) * np.exp(-t * 3.4 / seconds) * np.minimum(1, t * 40)).astype(np.float32)


def whistle() -> Audio:
    """A referee's whistle: a high note with a rattling pea."""
    t = np.arange(int(0.55 * RATE)) / RATE
    rattle = 1 + 0.35 * np.sin(2 * np.pi * 34 * t)
    return (np.sin(2 * np.pi * 2100 * t + 0.6 * np.sin(2 * np.pi * 34 * t)) * rattle * np.minimum(1, t * 60) * 0.4).astype(np.float32)


def whoosh() -> Audio:
    seconds = 0.5
    t = np.arange(int(seconds * RATE)) / RATE
    noise = np.random.default_rng(7).normal(size=len(t))
    smooth = np.convolve(noise, np.hanning(48) / 24, mode="same")
    return (smooth * np.sin(np.pi * t / seconds) ** 2).astype(np.float32)


# --- narration --------------------------------------------------------------------------------

def spoken_groups(words: list[dict]) -> list[list[dict]]:
    """Split a take at each [long pause], dropping stage directions."""
    groups: list[list[dict]] = [[]]
    inside, direction = False, []
    for word in (w for w in words if w["type"] == "word"):
        if word["text"].startswith("["):
            inside, direction = True, []
        if inside:
            direction.append(word["text"])
            if word["text"].endswith("]"):
                inside = False
                if " ".join(direction) == "[long pause]":
                    groups.append([])
            continue
        groups[-1].append(word)
    return [g for g in groups if g]


def breaks(take: Audio, groups: list[list[dict]]) -> list[tuple[float, float]]:
    """The silence between each pair of groups, as (speech stops, speech starts) in seconds.

    The timing data is only a guide: it can place the first word after a stage direction up to a second
    late. So the longest real silence between the neighbouring words decides where to cut.
    """
    quiet = envelope(take) < 10 ** (SILENCE_DB / 20)
    found = []
    for before, after in zip(groups, groups[1:], strict=False):
        low, high = int(before[-1]["start"] * 100), int(after[0]["end"] * 100)
        spots = np.flatnonzero(quiet[low:high]) + low
        if not len(spots):
            raise ValueError(f"no silence between '{before[-1]['text']}' and '{after[0]['text']}'")
        longest = max(np.split(spots, np.flatnonzero(np.diff(spots) > 1) + 1), key=len)
        found.append((longest[0] / 100, (longest[-1] + 1) / 100))
    return found


def slices(take: Audio, groups: list[list[dict]]) -> list[tuple[float, float]]:
    """Where each group of words starts and ends, checked to make sure no speech is left out."""
    gaps = breaks(take, groups)
    loud = np.flatnonzero(envelope(take) >= 10 ** (SILENCE_DB / 20))
    starts = [loud[0] / 100, *(start for _, start in gaps)]
    stops = [*(stop for stop, _ in gaps), (loud[-1] + 1) / 100]
    spans = [(max(0.0, a - 0.04), b + 0.1) for a, b in zip(starts, stops, strict=True)]
    kept = np.zeros(len(take) // (RATE // 100) + 2, dtype=bool)
    for start, stop in spans:
        kept[int(start * 100):int(stop * 100) + 1] = True
    if not kept[loud].all():
        raise ValueError(f"speech lost near {loud[~kept[loud]][0] / 100:.2f}s")
    return spans


def script_times(group: list[dict], start: float) -> list[list[float]]:
    """Word timings as claimed by the voice generator. Good to a few tenths of a second."""
    times = [[round(w["start"] - start, 3), round(w["end"] - start, 3)] for w in group]
    times[0][0] = 0.04  # speech is known to begin here, whatever the timing data says
    return times


def measured(name: str, seconds: float, count: int) -> list[list[float]] | None:
    """Word timings transcribed from the finished clip, if there are any for this exact recording."""
    path = RAW / "heard.json"
    entry = json.loads(path.read_text()).get(name) if path.exists() else None
    if not entry or len(entry["words"]) != count or abs(entry["seconds"] - seconds) > 0.08:
        return None
    return entry["words"]


def recording(name: str) -> tuple[Audio, list[list[dict]]] | None:
    """A narration take and its words, or nothing if it is not here. The clips made from it earlier are then left alone."""
    take, words = RAW / f"{name}.mp3", RAW / f"{name}.words.json"
    if not (take.exists() and words.exists()):
        log.info("no recording for %s, so its clips stay as they are", name)
        return None
    return load(take), spoken_groups(json.loads(words.read_text()))


def narration() -> dict[str, list[list[float]]]:
    timings: dict[str, list[list[float]]] = json.loads(VOICES.read_text()) if VOICES.exists() else {}

    def keep(take: Audio, groups: list[list[dict]], names: list[str]) -> None:
        for name, group, (start, stop) in zip(names, groups, slices(take, groups), strict=True):
            save(fade(level(take[int(start * RATE):int(stop * RATE)], -15), 0.008, 0.08), name, "96k")
            timings[name] = measured(name, stop - start, len(group)) or script_times(group, start)

    for book in BOOKS:
        if not (found := recording(f"voice-{book}")):
            continue
        take, groups = found
        if len(groups) != 6:
            raise ValueError(f"voice-{book}: expected a title and 5 pages, found {len(groups)} parts")
        keep(take, groups, [f"title-{book}", *(f"{book}-{n}" for n in range(1, 6))])

    if found := recording("voice-words"):
        take, parts = found
        take[: int(FIRST_ONE_ENDS * RATE)] = 0
        singles = [[w] for g in parts[:2] for w in g]
        if len(singles) != len(WORDS) or len(parts) != 5:
            raise ValueError(f"voice-words: found {len(singles)} words and {len(parts)} parts")
        keep(take, singles + parts[2:], [*(f"word-{w}" for w in WORDS), "say-found", "say-hooray", "say-pick"])

    for number, names in enumerate(NAMES, start=1):
        if not (found := recording(f"voice-names-{number}")):
            continue
        take, groups = found
        if len(groups) != len(names):
            raise ValueError(f"voice-names-{number}: expected {len(names)} names, found {len(groups)}")
        keep(take, groups, [f"name-{name}" for name in names])
    return timings


def loop(audio: Audio, seam: float = 2.0) -> Audio:
    """Fold the last `seam` seconds over the first so playback can repeat without a gap."""
    n = int(seam * RATE)
    ramp = np.sin(np.linspace(0, np.pi / 2, n)).astype(np.float32)
    body = audio[: len(audio) - n].copy()
    body[:n] = body[:n] * ramp + audio[-n:] * ramp[::-1]
    return body


def main() -> None:
    VOICES.write_text(json.dumps(narration(), separators=(",", ":")))
    effects = {p.stem: trim(load(p)) for p in RAW.glob("*.mp3") if not p.stem.startswith(("music-", "voice-"))}
    effects |= {name: resample(effects[source], rate) for name, (source, rate) in VARIATIONS.items() if source in effects}
    for name, audio in effects.items():
        soft = name in SOFT or VARIATIONS.get(name, ("",))[0] in SOFT
        save(fade(level(audio, -24 if soft else -18)), name)
    for name, audio in musical().items():
        save(fade(level(audio, -19)), name)
    for path in RAW.glob("music-*.mp3"):
        save(level(loop(trim(load(path), -30)), -20), path.stem, "96k")
    files = list(OUT.glob("*.mp3"))
    log.info("%d clips, %.1f MB", len(files), sum(f.stat().st_size for f in files) / 1e6)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    main()
