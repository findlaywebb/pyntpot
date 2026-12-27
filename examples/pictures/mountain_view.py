"""What the painter sees of the mountains, place by place, before a brush is wetted.

`View` holds it on the mountains' own grid: which row each place is in, how dark it is, where the snow and the mist lie and
where a name will stand. `on_page` puts a field of the grid over the whole sheet, and `places` puts points there.

It is a helper, not a picture.
"""

import dataclasses
from collections.abc import Sequence
from typing import Self

import numpy as np
from data_by_hand_kit import Plate, noise
from mountain_kit import NOWHERE, Peak, Range, smoothed

from pyntpot.ink import ramp, resized

type Page = tuple[float, float, float, float]
#: How high up each row the mist reaches, as a share of a mountain's height, and how little of its colour is left there.
_MIST = (0.62, 0.55, 0.50, 0.42, 0.30, 0.22, 0.10)
_LEAST = (0.16, 0.16, 0.18, 0.22, 0.26, 0.40, 0.66)


@dataclasses.dataclass(frozen=True)
class View:
    """The mountains' grid, what is seen at each of its places, and where it lies on the sheet.

    `row` is how near a place's mountain stands, or `NOWHERE`; `dark` is 0 in the light and 1 in shadow; `snow` and
    `clear` are 0 to 1, `clear` being 0 in thick mist; `bare` is false where a name stands; `up` is the height
    above the sea in pixels.
    """

    shape: tuple[int, int]
    k: float
    page: Page
    seen: Range
    row: np.ndarray
    dark: np.ndarray
    snow: np.ndarray
    clear: np.ndarray
    bare: np.ndarray
    up: np.ndarray

    @classmethod
    def of(
        cls, plate: Plate, peaks: Sequence[Peak], seen: Range, page: Page, room: np.ndarray
    ) -> Self:
        """Each mountain's light stretched to its own lightest and darkest, its snow, and the mist about its foot."""
        owner, step = seen.owner, seen.step
        h, w = owner.shape
        up = np.broadcast_to(((np.arange(h)[::-1] + 0.5) * step)[:, None], (h, w))
        soft = smoothed(seen.dark, 3.4 / step, owner)
        lumps = noise((h, w), (70 / step, 90 / step), 5) - 0.5
        lumps += 0.5 * (noise((h, w), (16 / step, 22 / step), 6) - 0.5)
        dark, snow, clear = (np.zeros((h, w), np.float32) for _ in range(3))
        row = np.full((h, w), NOWHERE, np.int16)
        for n, peak in enumerate(peaks):
            mine = owner == n
            if not mine.any():
                continue
            low, high = np.percentile(soft[mine], (12, 93))
            dark[mine] = np.clip((soft[mine] - low) / max(high - low, 1e-3), 0, 1.2)
            part = up[mine] / peak.high
            snow[mine] = ramp(
                part + 0.13 * lumps[mine] - 0.05 * (dark[mine] - 0.5),
                peak.snow - 0.025,
                peak.snow + 0.025,
            )
            least = _LEAST[peak.rank]
            clear[mine] = least + (1 - least) * ramp(
                part + 0.16 * lumps[mine], 0.02, _MIST[peak.rank]
            )
            row[mine] = peak.rank
        k = plate.sheet.scale
        rows = ((np.arange(h) + 0.5) * step + page[1]) * k
        columns = ((np.arange(w) + 0.5) * step + page[0]) * k
        last = np.array(room.shape) - 1
        there = np.ix_(
            np.minimum(rows.astype(int), last[0]), np.minimum(columns.astype(int), last[1])
        )
        return cls(plate.shape, k, page, seen, row, dark, snow, clear, room[there] < 0.25, up)  # noqa: PLR2004 - the edge of its room

    def on_page(self, field: np.ndarray) -> np.ndarray:
        """A field of the grid over the whole sheet, 0 outside the page."""
        out = np.zeros(self.shape, np.float32)
        left, top = round(self.page[0] * self.k), round(self.page[1] * self.k)
        size = self.seen.step * self.k
        h, w = field.shape
        big = resized(field.astype(np.float32), w=round(w * size), h=round(h * size))
        part = out[top : top + big.shape[0], left : left + big.shape[1]]
        part[:] = big[: part.shape[0], : part.shape[1]]
        return out

    def places(self, points: np.ndarray) -> np.ndarray:
        """Points of the grid, column and row, in full-size pixels of the sheet."""
        return (points + 0.5) * self.seen.step + np.array(self.page[:2])

    def cells(self, points: np.ndarray, lower: int = 0) -> tuple[np.ndarray, np.ndarray]:
        """The row and the column of the grid that each point of the sheet is in, or so many rows lower."""
        at = ((points - np.array(self.page[:2])) / self.seen.step).astype(int)
        h, w = self.row.shape
        return np.clip(at[:, 1] + lower, 0, h - 1), np.clip(at[:, 0], 0, w - 1)
