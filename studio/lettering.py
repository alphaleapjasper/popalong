"""The app's display font, as outlines that can be sculpted in clay."""
from __future__ import annotations

from pathlib import Path

import numpy as np

from clay import Clay, Mat, d_outline

FONT = Path(__file__).resolve().parent.parent / "node_modules/@fontsource/lilita-one/files/lilita-one-latin-400-normal.woff2"


class Letters:
    """The app's own display font, sculpted in clay."""

    def __init__(self) -> None:
        from fontTools.ttLib import TTFont

        font = TTFont(FONT)
        self.glyphs, self.names = font.getGlyphSet(), font.getBestCmap()
        self.em = font["head"].unitsPerEm
        self.advances = font["hmtx"]
        self.blown: dict[str, tuple] = {}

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
                if last is None:  # A loop with no corners at all, such as an "o".
                    last = ((offs[0][0] + offs[-1][0]) / 2, (offs[0][1] + offs[-1][1]) / 2)
                    points = [last]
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

    def _air(self, ch: str) -> tuple[np.ndarray, np.ndarray, float, float, np.ndarray]:
        """Blows the letter up like a balloon: how far out it bulges at each point of a grid, and how far each point is from its edge."""
        if ch not in self.blown:
            from scipy import ndimage, sparse
            from scipy.sparse.linalg import spsolve

            loops = self.outlines(ch)
            every = np.vstack(loops)
            low, high = every.min(axis=0) - 0.16, every.max(axis=0) + 0.16
            step = 0.005
            xs, ys = np.arange(low[0], high[0], step), np.arange(low[1], high[1], step)
            grid = np.stack(np.meshgrid(xs, ys, indexing="ij"), axis=-1).reshape(-1, 2).astype(np.float32)
            d = [d_outline(grid, loop) for loop in loops]
            inside = np.logical_xor.reduce([each < 0 for each in d])
            away = (np.where(inside, -1, 1) * np.min(np.abs(d), axis=0)).reshape(len(xs), len(ys))
            # Corners pressed out of dough are never sharp.
            away = ndimage.gaussian_filter(away, 0.013 / step)
            full = away < 0.006
            n = np.full(full.shape, -1)
            n[full] = np.arange(full.sum())
            rows, cols = [], []
            for axis in (0, 1):
                a, b = np.take(n, range(n.shape[axis] - 1), axis), np.take(n, range(1, n.shape[axis]), axis)
                both = (a >= 0) & (b >= 0)
                rows += [a[both], b[both]]
                cols += [b[both], a[both]]
            r, c = np.concatenate(rows), np.concatenate(cols)
            size = int(full.sum())
            pull = sparse.csr_matrix((np.full(len(r), -1.0), (r, c)), (size, size)) + sparse.diags(np.full(size, 4.0))
            swell = np.zeros(full.shape)
            swell[full] = spsolve(pull.tocsc(), np.full(size, step * step))
            # Beyond the edge it keeps falling away, so that the surface closes smoothly.
            swell = np.where(full, swell, -np.maximum(away - 0.006, 0) * 0.06)
            swell = ndimage.gaussian_filter(swell, 1.6)
            self.blown[ch] = (swell, away, float(low[0]), float(low[1]), np.array([step]))
        return self.blown[ch]

    def lump(self, clay: Clay, ch: str, mat: Mat, rim: bool, back: float = 0.0, bone: str = "root") -> Clay:
        """Adds a letter to some clay: a letter blown up like a balloon, or the soft, slightly bigger mount behind it."""
        from scipy import ndimage

        swell, away, x0, y0, step = self._air(ch)

        def look(table: np.ndarray, p: np.ndarray) -> np.ndarray:
            return ndimage.map_coordinates(table, [(p[:, 0] - x0) / step[0], (p[:, 1] - y0) / step[0]], order=3, mode="nearest")

        def balloon(p: np.ndarray) -> np.ndarray:
            # Flattened a little on top, so that wide strokes are no fatter than thin ones.
            u = look(swell, p) * 7.5
            u = np.where(u > 0, u / (1 + u * 28), u)
            z = p[:, 2] - back
            return (z * z - u) / np.sqrt(4 * z * z + 0.02)

        def mount(p: np.ndarray) -> np.ndarray:
            f = look(away, p) - 0.07
            half, soft = 0.062, 0.055
            e = np.stack([f + soft, np.abs(p[:, 2] - back) - (half - soft)], axis=1)
            return np.linalg.norm(np.maximum(e, 0), axis=1) + np.minimum(e.max(axis=1), 0) - soft

        every = np.vstack(self.outlines(ch))
        low, high = every.min(axis=0) - 0.13, every.max(axis=0) + 0.13
        return clay._add([(bone, mat, mount if rim else balloon)], None, (*low, back - 0.22), (*high, back + 0.22))
