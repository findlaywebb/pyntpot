"""Pen shading: tone made of strokes that lie side by side and follow the form.

Key function: `hatch`, which turns a tone and a direction into strokes, as point arrays `stamp`
and `ink_lines` take.

It inks nothing and chooses no nib: a caller tapers, colours and lays the strokes. It draws one
set of strokes that do not cross each other; crossed hatching is two calls laid together.

Invariants: every point of a stroke has a pixel under it whose tone is over 0; no point of a
stroke comes nearer to an earlier stroke's points than 0.55 of the spacing where it lies; no
stroke crosses itself; the strokes are a pure function of the arguments.
"""

import math

import numpy as np

from pyntpot.ink.checks import checked
from pyntpot.ink.polyline import Point

#: How near a running stroke may come to another, as a share of the spacing there.
_NEAREST = 0.55
#: Start points tried, for each square of the nearest spacing on the plate.
_STARTS = 1.2
#: The shortest and the longest stroke, as shares of the length asked for.
_LENGTHS = (0.5, 1.4)
#: The shortest stroke kept, in nearest spacings.
_SHORTEST = 2.5
#: A plate has rows and columns.
_PLANE = 2


class _Placed:
    """The points of the strokes placed so far, in cells one spacing wide.

    Plain lists, because it is asked once a step for the few points near one
    place, and an array costs more to call than to search.
    """

    def __init__(self, shape: tuple[int, int], cell: float) -> None:
        """An empty plate."""
        self.cell = cell
        self.rows, self.columns = (int(n / cell) + 1 for n in shape)
        self.cells: list[list[Point]] = [[] for _ in range(self.rows * self.columns)]

    def add(self, line: list[Point]) -> None:
        """Place a stroke."""
        for x, y in line:
            self.cells[int(y / self.cell) * self.columns + int(x / self.cell)].append((x, y))

    def near(self, x: float, y: float, gap: float) -> bool:
        """Whether a placed point lies within `gap` of here."""
        first = max(int((x - gap) / self.cell), 0)
        last = min(int((x + gap) / self.cell), self.columns - 1)
        top = max(int((y - gap) / self.cell), 0)
        bottom = min(int((y + gap) / self.cell), self.rows - 1)
        for row in range(top * self.columns, bottom * self.columns + 1, self.columns):
            for cell in self.cells[row + first : row + last + 1]:
                for px, py in cell:
                    if (px - x) ** 2 + (py - y) ** 2 < gap * gap:
                        return True
        return False


class _Field:
    """What a pen reads off the plate as it runs: the way to go and the spacing to keep."""

    def __init__(self, gap: np.ndarray, angle: np.ndarray, step: float) -> None:
        """The spacing and angle as plain lists, read a pixel at a time."""
        self.h, self.w = gap.shape
        self.gap = gap.tolist()
        self.cos, self.sin = np.cos(angle).tolist(), np.sin(angle).tolist()
        self.step = step

    def run(self, start: Point, sense: float, limit: float, placed: _Placed) -> list[Point]:
        """The points of a stroke from its start, one way, until something ends it."""
        x, y = start
        i, j = int(y), int(x)
        dx, dy = self.cos[i][j] * sense, self.sin[i][j] * sense
        out_x, out_y = dx, dy
        points: list[Point] = []
        for _ in range(int(limit / self.step)):
            x, y = x + dx * self.step, y + dy * self.step
            if not (0 <= x < self.w and 0 <= y < self.h):
                break
            i, j = int(y), int(x)
            gap = self.gap[i][j]
            if gap <= 0 or placed.near(x, y, _NEAREST * gap):
                break
            # A direction has no sense of its own: take the one that carries on.
            along_x, along_y = self.cos[i][j], self.sin[i][j]
            if along_x * dx + along_y * dy < 0:
                along_x, along_y = -along_x, -along_y
            dx, dy = along_x, along_y
            points.append((x, y))
            if dx * out_x + dy * out_y <= 0:
                break
        return points


def hatch(
    tone: np.ndarray,
    *,
    angle: float | np.ndarray,
    spacing_px: tuple[float, float] = (3.0, 12.0),
    length_px: float = 60.0,
    seed: int = 0,
) -> list[np.ndarray]:
    """Strokes that shade a plate, closer together where it is darker.

    The strokes start all over the plate, in no order, and each runs both ways
    along the angle until it meets another, the paper left bare or its own
    length. A stroke started later keeps the spacing where *it* lies. The spacing
    is held between the points of the strokes, which are half the nearest
    spacing apart, so a patch of bare paper narrower than that may be stepped
    over.

    Source: `streamlines` in docs/explanation/references.md.

    Args:
        tone: How dark each pixel is, `(h, w)` in 0 to 1. No stroke starts or
            runs where it is 0.
        angle: The way the strokes run, in radians from the plate's horizontal
            with y down: a number, or an `(h, w)` array. Half a turn more is the
            same direction. Where it is not finite there is no stroke.
        spacing_px: How far apart the strokes start, in render pixels, at a
            tone of 1 and at the palest tone there is.
        length_px: About how long a stroke is, in render pixels: from half to
            1.4 times this, where nothing stops it. A stroke that comes out
            shorter than 2.5 times the nearest spacing is left out, so a length
            well under that, or a dark patch narrower than it, gets none.
        seed: The seed the starts and lengths are drawn from.

    Returns:
        One `(n, 2)` array of render pixels a stroke, in the order they were
        placed. Its points run the way `angle` points where the stroke started,
        so a stroke may be tapered toward its end.

    Raises:
        ValueError: When the tone is not `(h, w)`, is outside 0 to 1 or is not
            finite; when the angle has another shape; when the spacings are not
            over 0 or not in order; or when the length is not finite or is under 0.
    """
    near, far = spacing_px
    gap, way = _read(tone, angle, (near, far))
    checked("length_px", length_px)
    h, w = gap.shape
    rng = np.random.default_rng(seed)
    count = math.ceil(_STARTS * h * w / near**2)
    starts = (rng.random((count, 2)) * (w, h)).tolist()
    halves = (rng.uniform(*_LENGTHS, count) * length_px / 2).tolist()
    step = near / 2
    field, placed = _Field(gap, way, step), _Placed((h, w), near)
    lines = []
    for (x, y), half in zip(starts, halves, strict=True):
        here = field.gap[int(y)][int(x)]
        if here <= 0 or placed.near(x, y, here):
            continue
        back = field.run((x, y), -1.0, half, placed)
        line = [*reversed(back), (x, y), *field.run((x, y), 1.0, half, placed)]
        if (len(line) - 1) * step >= _SHORTEST * near:
            placed.add(line)
            lines.append(np.array(line))
    return lines


def _read(
    tone: np.ndarray, angle: float | np.ndarray, spacing_px: tuple[float, float]
) -> tuple[np.ndarray, np.ndarray]:
    """The spacing at each pixel, 0 where no stroke goes, and the angle there."""
    if tone.ndim != _PLANE:
        raise ValueError(f"tone has shape {tone.shape}, and a tone is (h, w)")
    checked("tone", tone)
    if tone.max(initial=0.0) > 1:
        raise ValueError("tone goes over 1")
    near, far = spacing_px
    if not 0 < near <= far < math.inf:
        raise ValueError(f"spacing_px is (nearest, farthest), both over 0, got {spacing_px}")
    way = np.asarray(angle, np.float64)
    if way.ndim and way.shape != tone.shape:
        raise ValueError(f"angle has shape {way.shape}, and the tone is {tone.shape}")
    way = np.broadcast_to(way, tone.shape)
    drawn = (tone > 0) & np.isfinite(way)
    gap = np.where(drawn, far + (near - far) * tone.astype(np.float64), 0.0)
    return gap, np.where(drawn, way, 0.0)
