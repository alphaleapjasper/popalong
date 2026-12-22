"""Turn a transcript of the finished narration clips into exact word timings.

    python3 tools/align_words.py <marks.json> <transcript-words.json>

`marks.json` lists [clip, start, end] for clips that were joined into one recording and transcribed.
Results are added to art/raw-audio/heard.json, which tools/build_audio.py prefers over the script's
own timings. Words are matched letter by letter, so "T. Rex" lines up with "T-rex".
"""

from __future__ import annotations

import json
import logging
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HEARD = ROOT / "art" / "raw-audio" / "heard.json"
SPELLINGS = (("color", "colour"), ("cozy", "cosy"))
log = logging.getLogger("align_words")


def letters(text: str) -> str:
    plain = re.sub(r"[^a-z]", "", text.lower())
    plain = re.sub(r"^sh+$", "sh", re.sub(r"^br+$", "br", re.sub(r"^z+$", "z", plain)))
    for american, british in SPELLINGS:
        plain = plain.replace(american, british)
    return plain


def page_texts() -> dict[str, str]:
    source = "".join(path.read_text() for path in (ROOT / "src" / "data" / "books").glob("*.ts"))
    return {voice: text for text, voice in re.findall(r"text: '([^']+)',\s+voice: '([^']+)'", source)}


def align(wanted: list[str], heard: list[dict], offset: float) -> list[list[float]] | None:
    """Start and end of each wanted word, or None if something else was said."""
    spoken = [(letter, word) for word in heard for letter in letters(word["text"])]
    if "".join(letter for letter, _ in spoken) != "".join(letters(w) for w in wanted):
        return None
    times, at = [], 0
    for word in wanted:
        first, last = spoken[at][1], spoken[at + len(letters(word)) - 1][1]
        times.append([round(max(0.0, first["start"] - offset), 3), round(last["end"] - offset, 3)])
        at += len(letters(word))
    return times


def main(marks_path: str, words_path: str) -> None:
    raw = json.loads(Path(words_path).read_text())
    words = [w for w in (raw if isinstance(raw, list) else raw["words"]) if w.get("type", "word") == "word"]
    heard = json.loads(HEARD.read_text()) if HEARD.exists() else {}
    texts = page_texts()
    matched = 0
    for name, start, end in json.loads(Path(marks_path).read_text()):
        if name not in texts:
            continue
        mine = [w for w in words if start - 0.25 <= (w["start"] + w["end"]) / 2 < end + 0.25]
        times = align(texts[name].split(), mine, start)
        if times is None:
            log.warning("%s: heard '%s'", name, " ".join(w["text"] for w in mine))
            continue
        heard[name] = {"seconds": round(end - start, 2), "words": times}
        matched += 1
    HEARD.write_text(json.dumps(heard, indent=1))
    log.info("matched %d pages word for word", matched)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    main(sys.argv[1], sys.argv[2])
