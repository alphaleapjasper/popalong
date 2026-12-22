"""Cut Muse's magenta-backed sheets into web sprites.

art/raw/*.png  ->  public/art/*.webp  +  src/data/art.json

- chars-*   six puppets each: keyed, separated, trimmed, saved as <sprite>-a and <sprite>-b
- scene-*   two strips each: saved as <scene>-back and <scene>-mid
- ground-*, cover-*, wall: resized
- coco is painted pale, then dyed here into every colour Coco can turn

Anything not delivered yet gets a plain paper stand-in so the app always runs.
"""

from __future__ import annotations

import json
import logging
import os
import re
import sys
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path

import numpy as np
from numpy.typing import NDArray
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage

sys.path.insert(0, str(Path(__file__).resolve().parent))
from make_brief import COVERS, GROUNDS, RAW, ROOT, SCENES, SHEETS  # noqa: E402

OUT = ROOT / "public" / "art"
MANIFEST = ROOT / "src" / "data" / "art.json"
CACHE = ROOT / "art" / ".cut-cache.json"
SPRITE_HEIGHT = 640
MASK_ROWS = 24
GAP_RED = 150  # Backing seen through a gap is never darker than this. Purple paint usually is.
Array = NDArray[np.float32]
log = logging.getLogger("build_art")

COCO_DYES: dict[str, tuple[int, int, int]] = {
    "red": (226, 52, 44), "yellow": (250, 200, 40), "blue": (52, 122, 214), "orange": (244, 128, 36),
    "green": (84, 170, 74), "purple": (140, 82, 190), "pink": (244, 128, 170),
}

# Scenery behind the bookcase on phones and tablets, small enough for their memory.
VIEWS = ("sun-5", "wolf-2", "wind-4", "seed-5", "grapes-3", "hare-4", "wolf-4", "dino-5", "night-2", "feel-5", "wind-1")
# Front strips taken from another scene. The milestones painted for wind-1 looked like gravestones.
BORROWED_FRONTS = {"scene-wind-1": "scene-hare-2"}


def key_magenta(image: Image.Image) -> Image.Image:
    """Turn the pink backing into transparency and clean its tint off the paper edges.

    The backing varies between pictures (anything from hot pink to magenta) and carries soft shadows,
    so its colour is measured first, and pixels are judged by hue rather than brightness.
    """
    rgb = np.asarray(image.convert("RGB"), dtype=np.float32)
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    pinkness = np.minimum(r, b) - g
    saturation = pinkness / np.maximum(np.maximum(r, b), 1)
    sample = pinkness > 0.75 * np.percentile(pinkness, 99)
    backing = np.median(rgb[sample], axis=0)
    full = float(np.median(saturation[sample]))

    # Purple paint is nearly as saturated as the backing, so the balance of red and blue must match as well.
    brightest = np.maximum(np.maximum(r, b), 1)
    # Shadows on the backing lose blue faster than red, so there is more leeway on that side.
    blue_shift = b / brightest - backing[2] / backing.max()
    same_hue = (np.abs(r / brightest - backing[0] / backing.max()) < 0.13) & (blue_shift > -0.34) & (blue_shift < 0.17)
    core = (saturation > 0.72 * full) & (pinkness > 45) & same_hue
    # Deep shadow right beside the paper: almost no green, but still clearly bluer than any red paint.
    core |= (g < 0.1 * r) & (b > 0.36 * r) & (b < r) & (pinkness > 45)
    # The backing carries on past the edge of the picture, so the edge itself must not count as paper.
    core = ndimage.binary_dilation(ndimage.binary_erosion(core, border_value=1), mask=core)
    # Weaker pink with next to no green: shade on the backing, or a gap the backing colour never reached.
    weak = (saturation > 0.45 * full) & (pinkness > 30) & (r > 0.98 * b) & (g < 0.26 * r) & (blue_shift > -0.5)
    core = drop_paint(core, saturation, full, rgb) | flat_patches(weak & (r > GAP_RED), g, 200)
    core = ndimage.binary_propagation(core, mask=core | weak)
    mixed = np.clip(saturation / full, 0, 1)
    near = ndimage.binary_dilation(core, iterations=4)
    alpha = np.where(near, np.clip((0.86 - mixed) / 0.74, 0, 1), 1.0)
    alpha = np.where(core, np.minimum(alpha, 0.12), alpha)
    alpha = np.where(ndimage.binary_erosion(core, iterations=2, border_value=1), 0.0, alpha)

    # Take the backing colour back out of half-covered edge pixels, then cap any cast that is left.
    a = np.maximum(alpha, 0.25)[..., None]
    clean = (rgb - (1 - a) * backing) / a
    clean = np.where(near[..., None], clean, rgb)
    cap = clean[..., 1] + 14
    for channel in (0, 2):
        clean[..., channel] = np.where(near, np.minimum(clean[..., channel], cap), clean[..., channel])
    return Image.fromarray(np.dstack([np.clip(clean, 0, 255), alpha * 255]).astype(np.uint8), "RGBA")


def drop_paint(core: NDArray[np.bool_], saturation: Array, full: float, rgb: Array) -> NDArray[np.bool_]:
    """Forget enclosed patches that are only purple paint. Real gaps are as pure in colour as the backing, or as flat."""
    labels, count = ndimage.label(core)
    if not count:
        return core
    edge = np.unique(np.concatenate([labels[0], labels[-1], labels[:, 0], labels[:, -1]]))
    index = np.arange(count + 1)
    vivid = (ndimage.mean(saturation, labels, index) > 0.88 * full) & (ndimage.mean(rgb[..., 0], labels, index) > 200)
    keep = vivid | np.isin(index, edge)
    keep[0] = False
    return keep[labels] | flat_patches(core & (rgb[..., 0] > GAP_RED), rgb[..., 1], 12)


def flat_patches(area: NDArray[np.bool_], green: Array, smallest: int) -> NDArray[np.bool_]:
    """Patches of one even colour. Backing seen through a gap is flat, while paint always shows brush strokes."""
    labels, count = ndimage.label(area)
    if not count:
        return area
    inside = np.where(ndimage.binary_erosion(area, iterations=2), labels, 0)
    index = np.arange(count + 1)
    size = np.bincount(inside.ravel(), minlength=count + 1)
    present = np.flatnonzero(size >= smallest)
    flat = np.zeros(count + 1, dtype=bool)
    flat[present] = np.asarray(ndimage.standard_deviation(green, inside, present)) < 4.5
    flat[0] = False
    return flat[labels]


def pieces(keyed: Image.Image, minimum: float) -> list[tuple[int, int, int, int, NDArray[np.bool_]]]:
    """Bounding box and mask of every separate piece of paper larger than `minimum` of the sheet."""
    solid = np.asarray(keyed)[..., 3] > 128
    labels, _ = ndimage.label(ndimage.binary_dilation(solid, iterations=4))
    found = []
    for index, area in enumerate(np.bincount(labels.ravel())[1:], start=1):
        if area < minimum * solid.size:
            continue
        mask = labels == index
        rows, cols = np.flatnonzero(mask.any(axis=1)), np.flatnonzero(mask.any(axis=0))
        found.append((cols[0], rows[0], cols[-1] + 1, rows[-1] + 1, mask))
    return found


def lift(keyed: Image.Image, piece: tuple) -> Image.Image:
    left, top, right, bottom, mask = piece
    pixels = np.asarray(keyed).copy()
    pixels[..., 3] = np.where(mask, pixels[..., 3], 0)
    sprite = Image.fromarray(pixels, "RGBA").crop((left, top, right, bottom))
    return sprite.crop(sprite.getchannel("A").point(lambda v: 255 if v > 20 else 0).getbbox())


def bleed(sprite: Image.Image) -> Image.Image:
    """Spread edge colours into the transparent area so mipmaps never pull in a dark halo."""
    pixels = np.asarray(sprite).copy()
    empty = pixels[..., 3] < 8
    if empty.any() and not empty.all():
        nearest = ndimage.distance_transform_edt(empty, return_distances=False, return_indices=True)
        pixels[..., :3] = np.where(empty[..., None], pixels[..., :3][tuple(nearest)], pixels[..., :3])
    return Image.fromarray(pixels, "RGBA")


def tap_mask(sprite: Image.Image) -> list[str]:
    """A tiny picture of where the paper is, used to tell taps on paper from taps on gaps."""
    cols = max(4, round(MASK_ROWS * sprite.width / sprite.height))
    small = np.asarray(sprite.getchannel("A").resize((cols, MASK_ROWS), Image.Resampling.BOX))
    return ["".join("1" if v > 90 else "0" for v in row) for row in small]


def save_sprite(name: str, sprite: Image.Image, manifest: dict, height: int = SPRITE_HEIGHT, mask: bool = True) -> None:
    if sprite.height > height:
        sprite = sprite.resize((round(sprite.width * height / sprite.height), height), Image.Resampling.LANCZOS)
    bleed(sprite).save(OUT / f"{name}.webp", quality=78, alpha_quality=90, method=4, exact=True)
    entry = {"w": sprite.width, "h": sprite.height}
    manifest[name] = entry | ({"mask": tap_mask(sprite)} if mask else {})


def cut_sheet(name: str, manifest: dict) -> None:
    keyed = key_magenta(Image.open(RAW / f"{name}.png"))
    found = sorted(pieces(keyed, 0.0002), key=lambda p: (p[2] - p[0]) * (p[3] - p[1]), reverse=True)
    width, height = keyed.size
    cells: dict[tuple[int, int], list] = {}
    for piece in found:
        centre = ((piece[0] + piece[2]) / 2 / width, (piece[1] + piece[3]) / 2 / height)
        cells.setdefault((int(centre[0] * 3), int(centre[1] * 2)), []).append(piece)
    if len(cells) != 6:
        raise ValueError(f"{name}: expected 6 separate puppets, found {len(cells)} filled cells")
    for column, (sprite, *_rest) in enumerate(SHEETS[name]):
        poses = [lift(keyed, join(cells[(column, row)])) for row in (0, 1)]
        # One scale for both poses, so the puppet does not jump in size when it changes pose.
        shared = max(p.height for p in poses)
        for pose, image in zip("ab", poses, strict=True):
            save_sprite(f"{sprite}-{pose}", image, manifest, round(SPRITE_HEIGHT * image.height / shared))
            manifest[f"{sprite}-{pose}"]["scale"] = round(image.height / poses[0].height, 4)


def join(parts: list[tuple]) -> tuple:
    """Merge loose bits (a puff of steam, a spinning blade) with the puppet they belong to."""
    mask = np.logical_or.reduce([p[4] for p in parts])
    return (min(p[0] for p in parts), min(p[1] for p in parts), max(p[2] for p in parts), max(p[3] for p in parts), mask)


def cut_scene(name: str, manifest: dict) -> None:
    lender = BORROWED_FRONTS.get(name, name)
    for suffix, source in (("back", name), ("mid", lender)):
        strip = scene_strips(source)[suffix]
        strip = strip.resize((2048, round(strip.height * 2048 / strip.width)), Image.Resampling.LANCZOS)
        save_sprite(f"{name}-{suffix}", strip, manifest, 2048, mask=False)
        if suffix == "back" and name.removeprefix("scene-") in VIEWS:
            small = strip.resize((1024, round(strip.height / 2)), Image.Resampling.LANCZOS)
            save_sprite(name.replace("scene-", "view-"), small, manifest, 1024, mask=False)


@lru_cache(maxsize=2)
def scene_strips(name: str) -> dict[str, Image.Image]:
    """The tall scenery at the back and the low strip in front of it."""
    keyed = key_magenta(Image.open(RAW / f"{name}.png"))
    middle = strip_gap(keyed)
    # Sort whole pieces of paper, not rows of pixels, so a tall signpost in front is never sliced in two.
    layers: dict[str, list] = {"back": [], "mid": []}
    for piece in pieces(keyed, 0.004):
        layers["back" if (piece[1] + piece[3]) / 2 < middle else "mid"].append(piece)
    return {suffix: lift(keyed, join(parts)) for suffix, parts in layers.items()}


def strip_gap(keyed: Image.Image) -> int:
    """The row in the middle of the clear gap between the two strips."""
    cover = (np.asarray(keyed)[..., 3] > 128).mean(axis=1)
    low, high = int(keyed.height * 0.4), int(keyed.height * 0.85)
    clear = np.flatnonzero(cover[low:high] < 0.03)
    if not len(clear):
        return low + int(np.argmin(cover[low:high]))
    runs = np.split(clear, np.flatnonzero(np.diff(clear) > 1) + 1)
    longest = max(runs, key=len)
    return low + int(longest[len(longest) // 2])


def dye_coco(manifest: dict) -> None:
    """Dye the pale chameleon, keeping its eyes, cheeks, tongue and white paper border."""
    for pose in "ab":
        sprite = Image.open(OUT / f"coco-{pose}.webp").convert("RGBA")
        pixels = np.asarray(sprite, dtype=np.float32)
        rgb, alpha = pixels[..., :3], pixels[..., 3]
        border = ndimage.distance_transform_edt(alpha > 128)
        inside = np.clip((border - 11) / 5, 0, 1)
        light = rgb.mean(axis=2) / 255
        colourful = (rgb.max(axis=2) - rgb.min(axis=2)) / np.maximum(rgb.max(axis=2), 1)
        # Leave a white ring around each pupil.
        dark = ndimage.binary_opening((rgb.max(axis=2) < 70) & (alpha > 200), iterations=5)
        around = ndimage.distance_transform_edt(~ndimage.binary_dilation(dark, iterations=5))
        white = np.clip((sprite.height * 0.027 - around) / 3, 0, 1)
        body = (1 - white) * inside * np.clip((light - 0.3) / 0.2, 0, 1) * np.clip((0.3 - colourful) / 0.12, 0, 1)
        shade = np.clip(light / np.percentile(light[body > 0.5], 85), 0, 1.12)[..., None]
        for colour, dye in COCO_DYES.items():
            dyed = np.clip(shade ** 1.25 * np.array(dye, dtype=np.float32), 0, 255)
            mixed = rgb * (1 - body[..., None]) + dyed * body[..., None]
            image = Image.fromarray(np.dstack([mixed, alpha]).astype(np.uint8), "RGBA")
            save_sprite(f"coco-{colour}-{pose}", image, manifest)
            manifest[f"coco-{colour}-{pose}"]["scale"] = manifest[f"coco-{pose}"]["scale"]


def flat(name: str, size: tuple[int, int], quality: int = 80) -> None:
    image = Image.open(RAW / f"{name}.png").convert("RGB")
    ratio = max(size[0] / image.width, size[1] / image.height)
    image = image.resize((round(image.width * ratio), round(image.height * ratio)), Image.Resampling.LANCZOS)
    x, y = (image.width - size[0]) // 2, (image.height - size[1]) // 2
    image = image.crop((x, y, x + size[0], y + size[1]))
    if name in GROUNDS:
        image = shade_gutter(image)
    image.save(OUT / f"{name}.webp", quality=quality, method=4)


def paper_grain() -> None:
    """Brush strokes from the wall as a light grey, so the table can be tinted any colour."""
    light = np.asarray(Image.open(RAW / "wall.png").convert("L").resize((1024, 1024)), dtype=np.float32)
    light -= ndimage.gaussian_filter(light, 160, mode="wrap")
    tone = np.clip(226 + light * 1.9, 0, 255).astype(np.uint8)
    Image.fromarray(np.dstack([tone] * 3), "RGB").save(OUT / "grain.webp", quality=82, method=4)


def shade_gutter(image: Image.Image) -> Image.Image:
    """Darken the fold in the middle of a spread, like a real bound book."""
    across = np.abs(np.linspace(-1, 1, image.width, dtype=np.float32))
    shade = 1 - 0.3 * np.exp(-((across / 0.035) ** 1.2)) - 0.08 * np.exp(-((across / 0.16) ** 2))
    pixels = np.asarray(image, dtype=np.float32) * shade[None, :, None]
    return Image.fromarray(pixels.astype(np.uint8), "RGB")


# --- stand-ins for art that has not arrived ----------------------------------------------------

def stand_in_puppet(sprite: str, manifest: dict) -> None:
    hue = sum(map(ord, sprite)) * 47 % 360
    for pose, tilt in (("a", 0), ("b", 8)):
        image = Image.new("RGBA", (420, 480))
        draw = ImageDraw.Draw(image)
        draw.rounded_rectangle((30, 40, 390, 470), 150, fill="#fbf6ea")
        draw.rounded_rectangle((48, 58, 372, 452), 134, fill=f"hsl({hue}, 62%, {60 + tilt}%)")
        for x in (150, 270):
            draw.ellipse((x - 20, 180, x + 20, 220), fill="#2a2430")
        draw.chord((165, 240, 255, 300 + tilt * 6), 0, 180, fill="#7c2f3a")
        save_sprite(f"{sprite}-{pose}", image.filter(ImageFilter.SMOOTH), manifest)
        manifest[f"{sprite}-{pose}"]["scale"] = 1


def stand_in_scene(name: str, manifest: dict) -> None:
    hue = sum(map(ord, name)) * 31 % 360
    for suffix, tall, light in (("back", 860, 70), ("mid", 300, 50)):
        image = Image.new("RGBA", (2048, tall))
        draw = ImageDraw.Draw(image)
        for x in range(-100, 2200, 260):
            draw.ellipse((x, 6, x + 420, 420), fill="#fbf6ea")
            draw.ellipse((x + 12, 18, x + 408, 408), fill=f"hsl({hue}, 45%, {light}%)")
        draw.rectangle((0, 200, 2048, tall), fill=f"hsl({hue}, 45%, {light}%)")
        save_sprite(f"{name}-{suffix}", image, manifest, 2048, mask=False)


def stand_in_flat(name: str, size: tuple[int, int]) -> None:
    hue = sum(map(ord, name)) * 23 % 360
    Image.new("RGB", size, f"hsl({hue}, 42%, 62%)").save(OUT / f"{name}.webp", quality=80)


def make(job: tuple[str, str]) -> dict[str, dict]:
    """One picture's worth of work. Returns the manifest entries it produced."""
    kind, name = job
    manifest: dict[str, dict] = {}
    ready = (RAW / f"{name}.png").exists()
    if kind == "sheet":
        if ready:
            cut_sheet(name, manifest)
        else:
            for sprite, *_rest in SHEETS[name]:
                stand_in_puppet(sprite, manifest)
        if any(sprite == "coco" for sprite, *_rest in SHEETS[name]):
            dye_coco(manifest)
    elif kind == "scene":
        cut_scene(name, manifest) if ready else stand_in_scene(name, manifest)
    else:
        size = {"ground": (1536, 1024), "cover": (1024, 1280), "wall": (1024, 1024)}[kind]
        flat(name, size) if ready else stand_in_flat(name, size)
        if kind == "wall" and ready:
            paper_grain()
    return manifest


def stamp(name: str) -> float:
    source = RAW / f"{name}.png"
    return round((source.stat().st_mtime if source.exists() else 0) + Path(__file__).stat().st_mtime, 3)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    cache = json.loads(CACHE.read_text()) if CACHE.exists() else {}
    jobs = [("sheet", n) for n in SHEETS] + [("scene", n) for n in SCENES] + [("ground", n) for n in GROUNDS]
    jobs += [("cover", n) for n in COVERS] + [("wall", "wall")]
    waiting = [name for _, name in jobs if not (RAW / f"{name}.png").exists()]
    with ProcessPoolExecutor(max_workers=max(1, min(6, (os.cpu_count() or 2) - 2))) as pool:
        stale = [job for job in jobs if cache.get(job[1], {}).get("stamp") != stamp(job[1])]
        for (_, name), entries in zip(stale, pool.map(make, stale), strict=True):
            cache[name] = {"stamp": stamp(name), "entries": entries}
    manifest = {name: entry for _, job in jobs for name, entry in cache[job]["entries"].items()}
    CACHE.write_text(json.dumps(cache))
    MANIFEST.write_text(json.dumps(dict(sorted(manifest.items())), separators=(",", ":")))
    total = sum(f.stat().st_size for f in OUT.glob("*.webp")) / 1e6
    log.info("%d sprites, %.1f MB, waiting for %d images%s", len(manifest), total, len(waiting),
             ": " + ", ".join(waiting) if re.search("-v", " ".join(sys.argv)) else "")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    main()
