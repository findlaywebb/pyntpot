"""The paper under one stroke: hairs set down on a fine grid, and the mark they join into.

Key names: `Ground`, the grid; `MarkedPart`, the mark averaged down to the sheet's own pixels.

A hair is a point. Set down at every step it leaves a line, and the lines of neighbours join
into a mark: how far each place is touched is the most of any hair's reach there, and its tone
is the mean of theirs. Where that reach is held against the paper's tooth, the hollows of a
dry stroke are left bare.

It knows nothing of brushes but how wet and how wide one is.

Invariants: the grid is no larger than the sheet and a margin; a mark's box is inside the sheet.
"""

import math
from dataclasses import dataclass
from typing import Self

import numpy as np

from pyntpot.ink.noise import F32, blur, smoothstep
from pyntpot.ink.sheet import Sheet
from pyntpot.ink.tuft import BrushStroke
from pyntpot.ink.tuft_path import HandPath

#: How far around a stroke is worked with it, in pixels.
_MARGIN_PX = 6
#: How sharply a hair's reach is held against the tooth.
_CATCH = 0.34
#: A place touched less than this is outside the mark.
_TOUCHING = 0.3
#: The least weight a tone is read from.
_LEAST = 1e-4
#: How much more ink settles in the low places of the paper than on the high, where it is thin.
_SETTLED = 0.2
#: Tones run together over fewer cells than this are only joined.
_NO_FURTHER = 2.0
#: A grid of more cells than this is blurred by `blur`, which is the faster there.
_SMALL = 1 << 17


@dataclass(frozen=True, eq=False)
class MarkedPart:
    """One stroke on the sheet: its box, the ink there and the share of each pixel it covers."""

    box: tuple[int, int, int, int]
    ink: np.ndarray
    cover: np.ndarray


class Ground:
    """The fine grid under one stroke: how far into the tooth it is touched, and in what tone."""

    def __init__(self, box: tuple[int, int, int, int], fine: int, scale: float) -> None:
        """An untouched grid.

        Args:
            box: What it covers, in render pixels; it may hang over the sheet's edge.
            fine: Its cells to a render pixel.
            scale: Render pixels to a full-size one.
        """
        self.box, self.fine, self.grid = box, fine, scale * fine
        self._shape = (box[3] - box[1]) * fine, (box[2] - box[0]) * fine
        cells = self._shape[0] * self._shape[1]
        self._reach, self._tone, self._weight = (np.zeros(cells, F32) for _ in range(3))

    @classmethod
    def under(cls, path: HandPath, sheet: Sheet, fine: int) -> Self | None:
        """The grid for a stroke, over no more of it than the sheet and a margin; None off the sheet."""
        room = float(path.trail.max() + path.half.max()) + _MARGIN_PX
        low = np.floor((path.at.min(axis=0) - room) * sheet.scale).astype(int) - 1
        high = np.ceil((path.at.max(axis=0) + room) * sheet.scale).astype(int) + 1
        if (high <= 0).any() or (low >= (sheet.w, sheet.h)).any():
            return None
        over = math.ceil(_MARGIN_PX * sheet.scale) + 1
        low = np.maximum(low, -over)
        high = np.minimum(high, np.array([sheet.w, sheet.h]) + over)
        return cls((int(low[0]), int(low[1]), int(high[0]), int(high[1])), fine, sheet.scale)

    def touch(
        self,
        x: np.ndarray,
        y: np.ndarray,
        reach: np.ndarray,
        tone: np.ndarray,
        weight: float = 1.0,
    ) -> None:
        """Hairs set down at places in full-size pixels, each over the four nearest cells.

        Args:
            x: Where each hair is, across the sheet.
            y: Where it is, down the sheet.
            reach: How far into the tooth it touches.
            tone: The density it lays.
            weight: What its tone counts for beside another's at the same place.
        """
        rows, columns = self._shape
        cx = np.floor(x * self.grid - self.box[0] * self.fine - 0.5).astype(np.int64)
        cy = np.floor(y * self.grid - self.box[1] * self.fine - 0.5).astype(np.int64)
        inside = (cx >= 0) & (cy >= 0) & (cx < columns - 1) & (cy < rows - 1)
        if not inside.all():
            cx, cy, reach, tone = cx[inside], cy[inside], reach[inside], tone[inside]
        cell = cy * columns + cx
        for beside in (0, 1, columns, columns + 1):
            np.maximum.at(self._reach, cell + beside, reach)
        share = F32(weight) * np.maximum(reach, F32(1e-3))
        np.add.at(self._tone, cell, share * tone)
        np.add.at(self._weight, cell, share)

    def dried(self, stroke: BrushStroke, sheet: Sheet, tooth: np.ndarray) -> MarkedPart:
        """The hairs' marks joined up, held against the tooth, and averaged down to the sheet."""
        reach = self._reach.reshape(self._shape)
        high = self._tooth_under(tooth)
        tone = self._run_together(stroke)
        tone *= 1 + F32(_SETTLED) * (high - F32(0.5)) * np.clip(1.15 - tone, 0.15, 1)
        high = 0.5 + (high - 0.5) * F32(stroke.tuft.grain)
        outline = np.clip((_joined((reach > _TOUCHING).astype(F32)) - 0.36) / 0.34, 0, 1)
        cover = smoothstep(_joined(reach) - (1 - high), _CATCH) * outline
        x0, y0, x1, y1 = self.box
        box = max(x0, 0), max(y0, 0), min(x1, sheet.w), min(y1, sheet.h)
        part = slice(box[1] - y0, box[3] - y0), slice(box[0] - x0, box[2] - x0)
        ink = self._averaged(np.clip(tone * cover, 0, 1))[part]
        return MarkedPart(box, ink, self._averaged(cover)[part])

    def _run_together(self, stroke: BrushStroke) -> np.ndarray:
        """The tone between the hairs as well as under them: it runs further in a wet brush."""
        weight, tone = (a.reshape(self._shape) for a in (self._weight, self._tone))
        wet = stroke.dip.wet
        near = _joined(tone) / np.maximum(_joined(weight), _LEAST)
        far = (0.8 + 0.02 * stroke.tuft.width_px * wet) * self.grid
        if far < _NO_FURTHER:
            return near
        soaked = blur(tone, far) / np.maximum(blur(weight, far), _LEAST)
        return near + F32(0.25 + 0.5 * wet) * (soaked - near)

    def _tooth_under(self, tooth: np.ndarray) -> np.ndarray:
        """The sheet's tooth on the fine grid, its edge carried on past the sheet."""
        rows, row_share = self._read(self._shape[0], self.box[1], tooth.shape[0])
        columns, share = self._read(self._shape[1], self.box[0], tooth.shape[1])
        near = tooth[rows][:, columns] * (1 - share) + tooth[rows][:, columns + 1] * share
        next_row = tooth[rows + 1]
        far = next_row[:, columns] * (1 - share) + next_row[:, columns + 1] * share
        return near + (far - near) * row_share[:, None]

    def _read(self, cells: int, first: int, size: int) -> tuple[np.ndarray, np.ndarray]:
        """The pixel at or before the middle of each cell, and the share of the way to the next."""
        at = np.clip(first + (np.arange(cells) + 0.5) / self.fine - 0.5, 0, size - 1.001)
        low = at.astype(np.int64)
        return low, (at - low).astype(F32)

    def _averaged(self, field: np.ndarray) -> np.ndarray:
        """The fine grid's mean over each render pixel."""
        rows, columns = (n // self.fine for n in self._shape)
        return field.reshape(rows, self.fine, columns, self.fine).mean(axis=(1, 3), dtype=F32)


def _joined(field: np.ndarray) -> np.ndarray:
    """The gaps between neighbouring hairs closed: three passes of a mean over three cells each way."""
    if field.size > _SMALL:
        return blur(field, 1.0)
    out, third = field.copy(), F32(1 / 3)
    for _ in range(3):
        across = out.copy()
        across[:, 1:] += out[:, :-1]
        across[:, :-1] += out[:, 1:]
        out[:] = across
        out[1:] += across[:-1]
        out[:-1] += across[1:]
        out *= third * third
    return out
