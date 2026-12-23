"""The app's display font, as outlines that can be sculpted in clay."""
from __future__ import annotations

from pathlib import Path

import numpy as np

from clay import Clay, Mat, d_outline

FONT = Path(__file__).resolve().parent.parent / "node_modules/@fontsource/londrina-solid/files/londrina-solid-latin-900-normal.woff2"


class Letters:
    """The app's own display font, sculpted in clay."""

    def __init__(self) -> None:
        from fontTools.ttLib import TTFont

        font = TTFont(FONT)
        self.glyphs, self.names = font.getGlyphSet(), font.getBestCmap()
        self.em = font["head"].unitsPerEm
        self.advances = font["hmtx"]

    def width(self, ch: str) -> float:
        return self.advances[self.names[ord(ch)]][0] / self.em

    def outlines(self, ch: str) -> list[np.ndarray]:
        """The letter's edges, as closed loops of short straight lines."""
        from fontTools.pens.recordingPen import DecomposingRecordingPen

        pen = DecomposingRecordingPen(self.glyphs)
        self.glyphs[self.names[ord(ch)]].draw(pen)
        loops: list[np.ndarray] = []
        points: list[tuple[float, float]] = []
        for order, spots in pen.value:
            if order == "moveTo":
                points = [spots[0]]
            elif order == "lineTo":
                points.append(spots[0])
            elif order == "qCurveTo":
                *offs, last = spots
                for n, off in enumerate(offs):
                    end = last if n == len(offs) - 1 else ((off[0] + offs[n + 1][0]) / 2, (off[1] + offs[n + 1][1]) / 2)
                    a = points[-1]
                    points += [((1 - t) ** 2 * a[0] + 2 * t * (1 - t) * off[0] + t * t * end[0], (1 - t) ** 2 * a[1] + 2 * t * (1 - t) * off[1] + t * t * end[1]) for t in (0.25, 0.5, 0.75, 1)]
            elif order == "curveTo":
                a, (b, c, d) = points[-1], spots
                points += [tuple((1 - t) ** 3 * a[k] + 3 * t * (1 - t) ** 2 * b[k] + 3 * t * t * (1 - t) * c[k] + t**3 * d[k] for k in (0, 1)) for t in (0.2, 0.4, 0.6, 0.8, 1)]
            elif order in ("closePath", "endPath") and len(points) > 2:
                loops.append(np.array(points, dtype=np.float32) / self.em)
        return loops

    def lump(self, clay: Clay, ch: str, mat: Mat, rim: bool, back: float = 0.0, bone: str = "root") -> Clay:
        """Adds a letter to some clay: a plump face, or the flat, slightly bigger mount behind it."""
        loops = self.outlines(ch)

        def flat(p: np.ndarray) -> np.ndarray:
            d = [d_outline(p[:, :2], loop) for loop in loops]
            inside = np.logical_xor.reduce([each < 0 for each in d])
            return np.where(inside, -1, 1) * np.min(np.abs(d), axis=0)

        grow, half, soft, puff = (0.075, 0.075, 0.05, 0.0) if rim else (0.012, 0.045, 0.04, 0.34)

        def field(p: np.ndarray) -> np.ndarray:
            f = flat(p) - grow
            thick = half + puff * np.sqrt(np.clip(-f, 0, 0.09) + 1e-9)
            e = np.stack([f + soft, np.abs(p[:, 2] - back) - (thick - soft)], axis=1)
            return np.linalg.norm(np.maximum(e, 0), axis=1) + np.minimum(e.max(axis=1), 0) - soft

        every = np.vstack(loops)
        low, high = every.min(axis=0) - 0.12, every.max(axis=0) + 0.12
        return clay._add([(bone, mat, field)], None, (*low, back - 0.2), (*high, back + 0.2))
