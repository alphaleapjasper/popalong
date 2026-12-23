"""Make phone-sized copies of the finished artwork.

public/art/*.webp  ->  public/art/small/*.webp

A phone shows a book about 800 pixels wide, so it never needs the pictures a large tablet does.
Copies that are newer than their original are left alone.
"""

from __future__ import annotations

import logging
import os
import re
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_art import OUT, bleed  # noqa: E402

SMALL = OUT / "small"
ONE_SIZE = re.compile(r"^(view-|grain$|wall$)")  # Keep in step with src/data/pictures.ts.
# Share of the full size at which a picture is as sharp as a phone screen can show it.
SCALES = {"scene": 0.7, "ground": 0.6, "cover": 0.5}
CHARACTER_SCALE = 0.625
log = logging.getLogger("small_art")


def shrink(source: Path) -> int:
    """Write the small copy of one picture and return its size in bytes."""
    target = SMALL / source.name
    image = Image.open(source)
    scale = SCALES.get(source.stem.split("-")[0], CHARACTER_SCALE)
    size = (round(image.width * scale), round(image.height * scale))
    if image.mode == "RGBA":
        # Resizing forgets the colour of clear pixels, which would leave dark edges around the paper.
        small = bleed(image.resize(size, Image.Resampling.LANCZOS))
        small.save(target, quality=78, alpha_quality=90, method=6, exact=True)
    else:
        image.convert("RGB").resize(size, Image.Resampling.LANCZOS).save(target, quality=80, method=6)
    return target.stat().st_size


def is_stale(source: Path) -> bool:
    target = SMALL / source.name
    return not target.exists() or target.stat().st_mtime < source.stat().st_mtime


def main() -> None:
    SMALL.mkdir(parents=True, exist_ok=True)
    sources = sorted(path for path in OUT.glob("*.webp") if not ONE_SIZE.match(path.stem))
    stale = [path for path in sources if is_stale(path)]
    with ProcessPoolExecutor(max_workers=max(1, min(6, (os.cpu_count() or 2) - 2))) as pool:
        made = list(pool.map(shrink, stale))
    names = {path.name for path in sources}
    for copy in SMALL.glob("*.webp"):
        if copy.name not in names:
            copy.unlink()
    total = sum(path.stat().st_size for path in SMALL.glob("*.webp")) / 1e6
    log.info("%d small pictures made, %d in all, %.1f MB", len(made), len(names), total)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    main()
