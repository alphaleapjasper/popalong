"""Move artwork from art/inbox into art/raw under the names the art cutter expects.

    python3 tools/sort_inbox.py             file anything whose name already matches, list the rest
    python3 tools/sort_inbox.py --sheet     also draw a numbered contact sheet of the unknown images
    python3 tools/sort_inbox.py 3=chars-sun-2 4=scene-sun-1     name unknown images by number

Zip files are opened here too. Only pictures are taken out of them, and nothing in them is run.
"""

from __future__ import annotations

import io
import logging
import re
import sys
import zipfile
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
from make_brief import COVERS, GROUNDS, RAW, ROOT, SCENES, SHEETS  # noqa: E402

INBOX = ROOT / "art" / "inbox"
DONE = INBOX / "sorted"
CONTACT = ROOT / "art" / "contact-sheet.png"
PICTURES = {".png", ".jpg", ".jpeg", ".webp"}
MAX_BYTES = 60_000_000
WANTED = [*SHEETS, *SCENES, *GROUNDS, *COVERS, "wall"]
log = logging.getLogger("sort_inbox")


def unpack() -> None:
    for archive in sorted(INBOX.glob("*.zip")):
        with zipfile.ZipFile(archive) as bundle:
            for item in bundle.infolist():
                name = Path(item.filename).name  # the folder part is ignored, so nothing can escape the inbox
                if Path(name).suffix.lower() in PICTURES and not name.startswith(".") and item.file_size < MAX_BYTES:
                    (INBOX / name).write_bytes(bundle.read(item))
        DONE.mkdir(exist_ok=True)
        archive.rename(DONE / archive.name)


def match(path: Path) -> str | None:
    tidy = re.sub(r"[^a-z0-9]+", "-", path.stem.lower())
    return next((n for n in sorted(WANTED, key=len, reverse=True) if re.search(rf"(^|-){n}(-|$)", tidy)), None)


def file_away(path: Path, name: str) -> None:
    with Image.open(io.BytesIO(path.read_bytes())) as image:
        image.convert("RGB").save(RAW / f"{name}.png")
    DONE.mkdir(exist_ok=True)
    path.rename(DONE / path.name)
    log.info("%s <- %s", name, path.name)


def contact_sheet(paths: list[Path]) -> None:
    columns, cell = 4, 420
    sheet = Image.new("RGB", (columns * cell, -(-len(paths) // columns) * cell), "#222")
    draw = ImageDraw.Draw(sheet)
    for i, path in enumerate(paths):
        with Image.open(path) as image:
            thumb = image.convert("RGB")
            thumb.thumbnail((cell - 12, cell - 50))
        x, y = i % columns * cell + 6, i // columns * cell
        sheet.paste(thumb, (x, y + 40))
        draw.text((x + 4, y + 6), str(i + 1), fill="white", font_size=30)
    sheet.save(CONTACT)
    log.info("contact sheet: %s", CONTACT)


def main(arguments: list[str]) -> None:
    INBOX.mkdir(parents=True, exist_ok=True)
    unpack()
    unknown = sorted(p for p in INBOX.iterdir() if p.suffix.lower() in PICTURES)
    chosen = dict(a.split("=", 1) for a in arguments if "=" in a)
    for number, name in chosen.items():
        if name not in WANTED:
            raise SystemExit(f"{name} is not one of the pictures the books need")
        file_away(unknown[int(number) - 1], name)
    left = [p for p in unknown if p.exists()]
    for path in left:
        name = match(path)
        if name:
            file_away(path, name)
    left = [p for p in left if p.exists()]
    for i, path in enumerate(left, 1):
        log.info("%d: %s", i, path.name)
    if left and "--sheet" in arguments:
        contact_sheet(left)
    missing = [n for n in WANTED if not (RAW / f"{n}.png").exists()]
    log.info("%d of %d pictures ready", len(WANTED) - len(missing), len(WANTED))


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    main(sys.argv[1:])
