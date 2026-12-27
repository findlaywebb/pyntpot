"""The paper under some strokes: hairs set down on a fine grid, and the marks they join into.

Key names: `Ground`, the grid, on which each stroke has a part of its own; `MarkedPart`, one
stroke's mark averaged down to the sheet's own pixels; `soaks`, whether a stroke needs a grid to
itself.

A hair is a point. Set down at every step it leaves a line, and the lines of neighbours join
into a mark: how far each place is touched is the most of any hair's reach there, and its tone
is the mean of theirs. Where that reach is held against the paper's tooth, the hollows of a
dry stroke are left bare.

The parts of a grid are set out like tiles with a bare gap between them, so that many short strokes
go through each step as one array. It knows nothing of brushes but how wet, how wide and how
streaky one is.

Invariants: a stroke's part is no larger than the sheet and a margin; a mark's box is inside the
sheet; a mark is the same whichever strokes share its grid.
"""

import math
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Self

import numpy as np

from pyntpot.ink.noise import F32, blur, smoothstep
from pyntpot.ink.sheet import Sheet
from pyntpot.ink.tuft import BrushStroke
from pyntpot.ink.tuft_path import HandPath

#: How many cells `_joined` carries a hair's mark, one a pass, and how many cells it works at a time.
_CARRIED, _STRIP = 3, 1 << 16
#: How far past its outermost hair a stroke is worked, and how far apart two are kept, in cells.
_MARGIN, _APART = _CARRIED + 2, _CARRIED + 1
#: How sharply a hair's reach is held against the tooth.
_CATCH = 0.34
#: A place touched less than this is outside the mark. Where the share of touched cells about one
#: is under the second the mark has ended, and over that by the third it is whole.
_TOUCHING, _OUTSIDE, _EDGE = 0.3, 0.36, 0.34
#: The least weight a tone is read from.
_LEAST = 1e-4
#: How much more ink settles in the low places of the paper than on the high, where it is thin.
_SETTLED = 0.2
#: Tones run together over fewer cells than this are only joined.
_NO_FURTHER = 2.0

type Corner = tuple[int, int]


@dataclass(frozen=True, eq=False)
class MarkedPart:
    """One stroke on the sheet: its box, the ink there and the share of each pixel it covers."""

    box: tuple[int, int, int, int]
    ink: np.ndarray
    cover: np.ndarray


class Ground:
    """The fine grid under some strokes: how far into the tooth it is touched, and in what tone."""

    def __init__(self, boxes: np.ndarray, fine: int, scale: float) -> None:
        """An untouched grid.

        Args:
            boxes: What each stroke's part covers, in render pixels, `(strokes, 4)`; it may hang
                over the sheet's edge, and it is empty for a stroke that is off the sheet.
            fine: Its cells to a render pixel.
            scale: Render pixels to a full-size one.
        """
        self.boxes, self.fine, self.grid = boxes, fine, scale * fine
        sizes = np.maximum(boxes[:, 2:] - boxes[:, :2], 0)
        self._corners, (wide, tall) = _set_out(sizes.tolist(), math.ceil(_APART / fine))
        self._shape = tall * fine, wide * fine
        self._cells = sizes * fine
        self._reach, self._tone, self._weight = (
            np.zeros(self._shape[0] * self._shape[1], F32) for _ in range(3)
        )

    @classmethod
    def under(cls, path: HandPath, sheet: Sheet, fine: int) -> Self:
        """The grid for some strokes, over no more of each than the sheet and a margin."""
        tip = path.at + path.trail[..., None] * path.axis
        half = path.half[..., None]
        margin = math.ceil(_MARGIN / fine)
        low = np.minimum(path.at - half, tip - half).min(axis=1) * sheet.scale
        high = np.maximum(path.at + half, tip + half).max(axis=1) * sheet.scale
        size = np.array([sheet.w, sheet.h])
        low = np.clip(np.floor(low).astype(np.int64) - margin, -margin, size)
        high = np.clip(np.ceil(high).astype(np.int64) + margin, 0, size + margin)
        off = ((high <= 0) | (low >= size)).any(axis=1)
        low[off] = high[off] = np.clip(low[off], 0, size)
        return cls(np.concatenate([low, high], axis=1), fine, sheet.scale)

    def touch(
        self,
        who: np.ndarray,
        at: tuple[np.ndarray, np.ndarray],
        laid: tuple[np.ndarray, np.ndarray],
        touching: np.ndarray,
        weight: float = 1.0,
    ) -> None:
        """Hairs set down at places in full-size pixels, each over the four nearest cells.

        Args:
            who: Whose stroke each hair is of, of a shape that broadcasts to the others'.
            at: Where each hair is, across the sheet and down it.
            laid: How far into the tooth it touches, and the density it lays.
            touching: Whether it is on the paper.
            weight: What its tone counts for beside another's at the same place.
        """
        # A cell's place in its stroke's own part, by which one that has left the part is known.
        x0, y0 = (self.boxes[who, k] * self.fine for k in (0, 1))
        cx = np.floor(at[0] * self.grid - x0 - 0.5).astype(np.int64)
        cy = np.floor(at[1] * self.grid - y0 - 0.5).astype(np.int64)
        columns, rows = (self._cells[who, k] for k in (0, 1))
        on = touching & (cx >= 0) & (cy >= 0) & (cx < columns - 1) & (cy < rows - 1)
        left, top = (self._corners[who, k] * self.fine for k in (0, 1))
        across = self._shape[1]
        cell = ((cy + top) * across + cx + left)[on]
        reach, tone = (np.broadcast_to(field, on.shape)[on] for field in laid)
        for beside in (0, 1, across, across + 1):
            np.maximum.at(self._reach, cell + beside, reach)
        share = F32(weight) * np.maximum(reach, F32(1e-3))
        np.add.at(self._tone, cell, share * tone)
        np.add.at(self._weight, cell, share)

    def dried(
        self, strokes: Sequence[BrushStroke], sheet: Sheet, tooth: np.ndarray
    ) -> list[MarkedPart]:
        """Each stroke's hairs joined up, held against the tooth, and averaged down to the sheet.

        Only the cells a mark reaches are worked: a slanting line leaves most of its box bare.
        """
        reach = self._reach.reshape(self._shape)
        joined = _joined((reach > _TOUCHING).astype(F32)).ravel()
        live = np.flatnonzero(joined > _OUTSIDE)
        rows, columns = np.divmod(live, max(self._shape[1], 1))
        pixels, who = self._pixels(rows, columns)
        high = self._tooth_under(tooth, rows, columns, who)
        tone = self._run_together(strokes, live)
        tone *= 1 + F32(_SETTLED) * (high - F32(0.5)) * np.clip(1.15 - tone, 0.15, 1)
        grain = np.array([stroke.tuft.grain for stroke in strokes], F32)[who]
        low = 0.5 - (high - F32(0.5)) * grain
        outline = np.minimum((joined[live] - F32(_OUTSIDE)) / F32(_EDGE), 1)
        cover = smoothstep(_joined(reach).ravel()[live] - low, _CATCH) * outline
        ink = self._averaged(np.clip(tone * cover, 0, 1), pixels)
        return self._parted(sheet, ink, self._averaged(cover, pixels))

    def _parted(self, sheet: Sheet, ink: np.ndarray, cover: np.ndarray) -> list[MarkedPart]:
        """Each stroke's own part of what was worked together, as far as the sheet goes."""
        marks = []
        for (x0, y0, x1, y1), (left, top) in zip(
            self.boxes.tolist(), self._corners.tolist(), strict=True
        ):
            box = max(x0, 0), max(y0, 0), min(x1, sheet.w), min(y1, sheet.h)
            rows = slice(top + box[1] - y0, top + box[3] - y0)
            columns = slice(left + box[0] - x0, left + box[2] - x0)
            marks.append(MarkedPart(box, ink[rows, columns], cover[rows, columns]))
        return marks

    def _pixels(self, rows: np.ndarray, columns: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """The render pixel each cell is in, as a place in the flat field of them, and whose it is."""
        down, across = (n // self.fine for n in self._shape)
        owner = np.zeros((down, across), np.int64)
        sizes = (self._cells // self.fine).tolist()
        for one, ((x, y), (wide, tall)) in enumerate(
            zip(self._corners.tolist(), sizes, strict=True)
        ):
            owner[y : y + tall, x : x + wide] = one
        pixels = rows // self.fine * across + columns // self.fine
        return pixels, owner.ravel()[pixels]

    def _run_together(self, strokes: Sequence[BrushStroke], live: np.ndarray) -> np.ndarray:
        """The tone between the hairs as well as under them: it runs further in a wet brush."""
        weight, tone = (a.reshape(self._shape) for a in (self._weight, self._tone))
        near = _joined(tone).ravel()[live] / np.maximum(_joined(weight).ravel()[live], _LEAST)
        far = max(_soaked_cells(stroke, self.grid) for stroke in strokes)
        if far < _NO_FURTHER or not live.size:
            return near
        soaked = blur(tone, far).ravel()[live]
        soaked /= np.maximum(blur(weight, far).ravel()[live], _LEAST)
        return near + F32(0.25 + 0.5 * strokes[0].dip.wet) * (soaked - near)

    def _tooth_under(
        self, tooth: np.ndarray, rows: np.ndarray, columns: np.ndarray, who: np.ndarray
    ) -> np.ndarray:
        """The sheet's tooth at the middle of each cell, its edge carried on past the sheet."""
        first = self.boxes[:, :2] - self._corners
        x, across = self._read(columns, first[who, 0], tooth.shape[1])
        y, down = self._read(rows, first[who, 1], tooth.shape[0])
        flat, size = tooth.ravel(), tooth.shape[1]
        at = y * size + x
        near = flat[at] + (flat[at + 1] - flat[at]) * across
        at += size
        far = flat[at] + (flat[at + 1] - flat[at]) * across
        return near + (far - near) * down

    def _read(
        self, cells: np.ndarray, first: np.ndarray, size: int
    ) -> tuple[np.ndarray, np.ndarray]:
        """The pixel at or before the middle of each cell, and the share of the way to the next."""
        at = np.clip(first + (cells + 0.5) / self.fine - 0.5, 0, size - 1.001)
        low = at.astype(np.int64)
        return low, (at - low).astype(F32)

    def _averaged(self, field: np.ndarray, pixels: np.ndarray) -> np.ndarray:
        """The mean over each render pixel of what its cells hold."""
        down, across = (n // self.fine for n in self._shape)
        total = np.bincount(pixels, field, down * across) / self.fine**2
        return total.reshape(down, across).astype(F32)


def soaks(stroke: BrushStroke, grid: float) -> bool:
    """Whether a stroke's tones run further than its hairs join, so that it is worked by itself.

    Args:
        stroke: The stroke.
        grid: The fine grid's cells to a full-size pixel.
    """
    return _soaked_cells(stroke, grid) >= _NO_FURTHER


def _soaked_cells(stroke: BrushStroke, grid: float) -> float:
    """How far tones run together under a stroke, in cells."""
    return (0.8 + 0.02 * stroke.tuft.width_px * stroke.dip.wet) * grid


def _set_out(sizes: list[Corner], apart: int) -> tuple[np.ndarray, Corner]:
    """Where to put boxes of these widths and heights, in rows, the tallest first; and the room it takes."""
    room = sum((wide + apart) * (tall + apart) for wide, tall in sizes)
    widest = max(*(wide for wide, _ in sizes), math.isqrt(room))
    corners = np.zeros((len(sizes), 2), np.int64)
    x = y = row = furthest = 0
    for one in sorted(range(len(sizes)), key=lambda k: -sizes[k][1]):
        wide, tall = sizes[one]
        if x + wide > widest:
            x, y, row = 0, y + row + apart, 0
        corners[one] = x, y
        x, row = x + wide + apart, max(row, tall)
        furthest = max(furthest, x - apart)
    return corners, (furthest, y + row)


def _joined(field: np.ndarray) -> np.ndarray:
    """The gaps between neighbouring hairs closed: three passes of a mean over three cells each way.

    It is `blur` at its least, written for a grid: a strip of rows is worked at a time, so that all
    three passes are over before its cells have left the processor's cache.
    """
    down, across = field.shape
    out = np.empty_like(field)
    strip = max(_STRIP // max(across, 1), 2 * _CARRIED)
    for top in range(0, down, strip):
        rows = min(strip, down - top)
        low, high = max(top - _CARRIED, 0), min(top + rows + _CARRIED, down)
        part = np.zeros((rows + 2 * _CARRIED, across + 2 * _CARRIED), F32)
        start = low - top + _CARRIED
        part[start : start + high - low, _CARRIED:-_CARRIED] = field[low:high]
        for _ in range(_CARRIED):
            summed = part[:, :-2] + part[:, 1:-1]
            summed += part[:, 2:]
            part = summed
        for _ in range(_CARRIED):
            summed = part[:-2] + part[1:-1]
            summed += part[2:]
            part = summed
        np.multiply(part, F32(1 / 9**_CARRIED), out=out[top : top + rows])
    return out
