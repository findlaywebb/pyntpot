"""Hills shaded by hachures: strokes straight down the fall, in rows, each row between two heights.

Key names: `hatch_rows`, which turns a field of heights into strokes and how wide each is, a `HatchedRows` that `ink_lines`
takes with a `Pen`; `Light`, where the light comes from and how dark the sides of a hill get.

A stroke is short where the ground is steep and long where it is gentle. `hatch` scatters strokes of about one length by tone,
and cannot start and end one at two heights.

It inks nothing and smooths nothing: a caller takes the grain out of the heights first. It knows no scale of metres and no sheet.

Invariants: no stroke leaves its row; none starts on level ground, or runs over a crest, off the plate, where it is asked to
leave bare or where the height is not finite; what is left bare moves no other stroke; a level's strokes are drawn from the seed, the
level's number and where its line lies, so the same field sampled finer, with its spacing in
proportion, has the same strokes in proportion, but where a rounding falls the other way.
"""

import math
from dataclasses import dataclass

import numpy as np

from pyntpot.ink.keyed import keyed_rng
from pyntpot.ink.level_tracing import level_lines
from pyntpot.ink.noise import F32

#: How wide a row is, in spacings, on ground as dark as it gets, and on ground so level that it is left bare.
_STEEP, _LEVEL = 3.0, 34.0
#: How much further apart than the spacing the strokes of the gentlest ground stand, as a share of it.
_OPENS = 1 / 3
#: The most a stroke is long, and how far it is followed at a time, in spacings; and the most it is followed at a time as a
#: share of its row, which on a cliff is narrower than a spacing.
_LONGEST, _STEP, _STEP_OF_ROW = 22.0, 0.2, 0.1
#: The shortest stroke, in spacings, and as a share of its row where that is less. One cut shorter is a speck.
#: Both fall between two whole steps, or rounding would choose which strokes are drawn.
_SHORTEST, _SHORTEST_OF_ROW = 1.1, 0.45
#: How the ink grows with the slope and with the shade: the powers of each.
_SLOPES, _SHADES = 0.55, 1.3
#: The finest stroke, as a share of the spacing.
_FINEST = 0.29
#: How far a stroke strays along its row, in spacings, and how far one is from the next in width, as shares.
_STRAYS, _VARIES = 0.10, 0.08
#: How uneven a row's edges are, as shares of its height, on a row this many spacings wide or less and on one this many or more.
#: Even edges on gentle ground read as terraces.
_LOOSE, _LOOSE_AT = (0.02, 0.08), (3.0, 12.0)
#: A stroke ends where the fall has turned this far from its own at the start, as a cosine, or eased to this share of
#: its slope there: at a crest or in a hollow, which are left white.
_TURNED, _EASED = 0.80, 0.40
#: Where two neighbours come nearer than this share of their spacing, every other one ends, or a hollow fills with ink.
_CROWDED = 0.55
#: A level's line with fewer strokes than this is round a spike or a pit, and would be drawn as a star.
_FEWEST = 7
#: The most rows there are in one field.
_MOST_ROWS = 10_000
#: How finely a line's place names it, in spacings.
_CELL = 8.0
#: How a graver cuts: set in at the top, widest soon after, and lifted out at the foot. Places along it, and shares of its width.
_CUT = ((0.0, 0.15, 0.6, 1.0), (0.88, 1.0, 0.92, 0.55))
#: How many widths are given along a stroke.
_WIDTHS = 9
#: A mask covers a pixel over this.
_HALF = 0.5
#: Heights have rows and columns, and at least two of each.
_PLANE = 2
_NO_SLOPE = 1e-12


@dataclass(frozen=True, kw_only=True)
class Light:
    """Where a slanting light comes from, and how dark it leaves the two sides of a hill.

    `lit` and `shaded` are how much of the paper the ink covers on the steepest ground, facing the light and facing
    away from it. Gentler ground has less.

    Attributes:
        azimuth_deg: Where it comes from, in degrees clockwise from the top of the paper. Engravers' light
            comes from the upper left.
        lit: The share facing the light, 0 to 1.
        shaded: The share facing away, 0 to 1.

    Raises:
        ValueError: When the azimuth is not finite, or a share is outside 0 to 1.
    """

    azimuth_deg: float = 315.0
    lit: float = 0.34
    shaded: float = 0.78

    def __post_init__(self) -> None:
        """Refuse what no light is."""
        if not math.isfinite(self.azimuth_deg):
            raise ValueError(f"azimuth_deg is an angle, got {self.azimuth_deg}")
        for name in ("lit", "shaded"):
            if not 0 <= getattr(self, name) <= 1:
                raise ValueError(f"{name} is a share from 0 to 1, got {getattr(self, name)}")


@dataclass(frozen=True, eq=False)
class HatchedRows:
    """Hachures: each stroke's points, from its top to its foot, and its widths along them.

    `ink_lines(rows.lines, Pen(width_px=1.0), sheet, widths=rows.widths)` inks them.

    Attributes:
        lines: One `(n, 2)` array of x and y a stroke, in the field's pixels.
        widths: One array a stroke of how wide it is, in the field's pixels, sampled evenly from its top to its foot.
    """

    lines: list[np.ndarray]
    widths: list[np.ndarray]


@dataclass(frozen=True, eq=False)
class _Ground:
    """The heights, NaN where there is no ground, how fast they rise to the right and down, and where no stroke goes."""

    height: np.ndarray
    right: np.ndarray
    down: np.ndarray
    bare: np.ndarray

    @classmethod
    def of(cls, height: np.ndarray, bare: np.ndarray | None) -> "_Ground":
        """The ground under a field of heights, bare where one is not finite or its slope is not known."""
        height = np.where(np.isfinite(height), height, np.nan).astype(F32)
        down, right = np.gradient(height)
        unknown = np.isnan(height + right + down)
        kept = unknown if bare is None else unknown | (np.asarray(bare) > _HALF)
        return cls(height, np.where(unknown, 0, right), np.where(unknown, 0, down), kept)

    def slope(self, at: np.ndarray) -> np.ndarray:
        """How fast the ground rises at places, to the right and down, `(n, 2)`."""
        return np.stack([_read(self.right, at), _read(self.down, at)], 1)

    def closed(self, at: np.ndarray) -> np.ndarray:
        """Whether each place is off the plate, or on a pixel that no stroke goes on."""
        h, w = self.bare.shape
        x, y = at.T
        off = (x < 0) | (y < 0) | (x >= w) | (y >= h)
        column, row = (np.clip(v, 0, most - 1).astype(np.intp) for v, most in ((x, w), (y, h)))
        return off | self.bare[row, column]


@dataclass(frozen=True, eq=False)
class _Starts:
    """Where each stroke crosses the middle of its row, in order along each level's line.

    `middle` is the height there, `gap` how far from the next it stands, `order` its number along its line, and `drawn` four
    draws of its own from a normal distribution.
    """

    at: np.ndarray
    middle: np.ndarray
    gap: np.ndarray
    order: np.ndarray
    drawn: np.ndarray


def hatch_rows(
    height: np.ndarray,
    *,
    row: float,
    spacing_px: float = 4.5,
    light: Light | None = None,
    bare: np.ndarray | None = None,
    seed: int = 0,
) -> HatchedRows:
    """Strokes that shade a hill as an engraver of maps did, in rows, each row between two heights.

    A row is as wide on the paper as its height is over the slope. Ground is as dark as it gets where a row is
    three spacings wide or less, and is left bare as level where it is over 34. So choose `row` for the
    rows of a middling slope to be from three to nine spacings wide. A stroke is never longer than 22 spacings: on
    gentle ground it lies about the middle of its row.

    Where slopes differ by a hundredfold, as over a continent, no one `row` suits them all: hand it a root
    of the heights, which falls the same way.

    A crest and a hollow come out white, since a stroke ends where the fall turns. A field with
    grain in it has a crest at every grain: `blurred` takes it out.

    It takes about 0.1 ms of processor time a stroke, and 35 ms a row for each million pixels.

    Source: `hachures` in docs/explanation/references.md.

    Args:
        height: The heights over the paper, `(h, w)`, in any unit. Where one is not finite there is no ground.
        row: The height between a row's two edges, in that unit. The edges are at its multiples.
        spacing_px: How far apart the strokes stand on the steepest ground, in the field's own pixels. On the gentlest it
            is a third more.
        light: Where the light comes from, and how dark the ground gets. From the upper left when this is not given.
        bare: Where no stroke goes, an `(h, w)` mask in 0 to 1: a name, a road, a lake. A stroke stops at it.
        seed: The seed of the hand's unevenness.

    Returns:
        The strokes and their widths, row by row from the lowest.

    Raises:
        ValueError: When the heights are not `(h, w)` with two rows and two columns or more, the mask has
            another shape, `row` or `spacing_px` is not finite and over 0, or the heights would take over
            10,000 rows.
    """
    _check(height, bare, row, spacing_px)
    ground = _Ground.of(height, bare)
    starts = _placed(ground, row, spacing_px, seed)
    if starts is None:
        return HatchedRows([], [])
    slope = ground.slope(starts.at)
    wide = row / np.maximum(np.hypot(*slope.T), _NO_SLOPE)
    loose = np.interp(wide / starts.gap, _LOOSE_AT, _LOOSE)
    reach = row * (_HALF - np.abs(starts.drawn[:, 1:3]) * loose[:, None])
    step = np.minimum(_STEP * starts.gap, _STEP_OF_ROW * wide)
    drawn = ~ground.closed(starts.at) & (wide <= _LEVEL * spacing_px)
    up, tops = _followed(ground, starts, reach[:, 0], step, drawn)
    low, feet = _followed(ground, starts, -reach[:, 1], step, drawn)
    drawn &= (tops + feet) * step >= np.minimum(_SHORTEST * starts.gap, _SHORTEST_OF_ROW * wide)
    ink = np.minimum(_STEEP * spacing_px / wide, 1) ** _SLOPES * _shade(slope, light or Light())
    broad = np.maximum(ink * starts.gap, _FINEST * spacing_px)
    broad *= 1 + _VARIES * starts.drawn[:, 3]
    cut = np.interp(np.linspace(0, 1, _WIDTHS), *_CUT)
    return HatchedRows(
        [
            np.concatenate([up[n, tops[n] : 0 : -1], low[n, : feet[n] + 1]])
            for n in np.flatnonzero(drawn)
        ],
        [each * cut for each in broad[drawn]],
    )


def _check(height: np.ndarray, bare: np.ndarray | None, row: float, spacing_px: float) -> None:
    """Refuse what `hatch_rows` says it refuses."""
    if height.ndim != _PLANE or min(height.shape) < _PLANE:
        raise ValueError(
            f"height has shape {height.shape}, and heights are (h, w), two of each or more"
        )
    if bare is not None and np.shape(bare) != height.shape:
        raise ValueError(f"bare has shape {np.shape(bare)}, and the heights are {height.shape}")
    for name, value in (("row", row), ("spacing_px", spacing_px)):
        if not 0 < value < math.inf:
            raise ValueError(f"{name} is over 0 and finite, got {value}")


def _read(field: np.ndarray, at: np.ndarray) -> np.ndarray:
    """A field read between its pixels at places, `(n, 2)`; past its edge it is its edge's."""
    h, w = field.shape
    x, y = np.clip(at[:, 0] - _HALF, 0, w - 1), np.clip(at[:, 1] - _HALF, 0, h - 1)
    column, row = np.minimum(x.astype(np.intp), w - 2), np.minimum(y.astype(np.intp), h - 2)
    across, under = x - column, y - row
    upper = field[row, column] * (1 - across) + field[row, column + 1] * across
    lower = field[row + 1, column] * (1 - across) + field[row + 1, column + 1] * across
    return upper * (1 - under) + lower * under


def _shade(slope: np.ndarray, light: Light) -> np.ndarray:
    """The ink on the steepest ground that rises this way: `lit` facing the light, `shaded` facing away, and between."""
    turn = math.radians(light.azimuth_deg)
    # The ground falls against its rise, so what rises toward the light faces away from it.
    away = slope @ np.array([math.sin(turn), -math.cos(turn)])
    away = away / np.maximum(np.hypot(*slope.T), _NO_SLOPE)
    # Straight toward the light a rounding may fall under 0, and has no such power.
    return light.lit + (light.shaded - light.lit) * (np.maximum(1 + away, 0) / 2) ** _SHADES


def _placed(ground: _Ground, row: float, spacing_px: float, seed: int) -> _Starts | None:
    """The starts of every row's strokes, or `None` where no line is long enough for a row."""
    known = ground.height[np.isfinite(ground.height)]
    if not known.size or known.min() == known.max():
        return None
    low, high = float(known.min()), float(known.max())
    if (count := (high - low) / row) > _MOST_ROWS:
        raise ValueError(
            f"row is {row:g}, and heights from {low:g} to {high:g} would take {count:,.6g} rows of it: "
            f"{_MOST_ROWS:,} is the most"
        )
    found = []
    for number in range(math.floor(known.min() / row), math.ceil(known.max() / row)):
        middle = (number + _HALF) * row
        for line in level_lines(ground.height, middle):
            legs = (line[1:] + line[:-1]) / 2
            steep = np.minimum(np.hypot(*ground.slope(legs).T) * _STEEP * spacing_px / row, 1)
            gap = spacing_px * (1 + _OPENS * (1 - steep))
            along = np.append(0.0, np.cumsum(np.hypot(*np.diff(line, axis=0).T) / gap))
            count = round(along[-1])
            if count < _FEWEST:
                continue
            rng = keyed_rng(seed, number, *np.rint(line[0] / (_CELL * spacing_px)).astype(int))
            first, drawn = rng.random(), rng.normal(size=(count, 4))
            marks = (np.arange(count) + first + _STRAYS * drawn[:, 0]) * along[-1] / count
            at = np.stack([np.interp(marks, along, line[:, axis]) for axis in (0, 1)], 1)
            apart = np.interp(marks, (along[1:] + along[:-1]) / 2, gap)
            found.append((at, np.full(count, middle), apart, np.arange(count), drawn))
    return _Starts(*map(np.concatenate, zip(*found, strict=True))) if found else None


def _followed(
    ground: _Ground, starts: _Starts, reach: np.ndarray, step: np.ndarray, drawn: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """Each stroke from its place for as much height as its reach, up the fall where that is over 0 and down it under.

    Returns the points of each, a step apart, and which of them is its last. One that is not drawn is followed too, since those beside
    it keep clear of it.
    """
    at, limit, way = starts.at, starts.middle + reach, np.sign(reach)
    slope = first = ground.slope(at)
    begun = np.hypot(*first.T)
    steps = math.ceil(_LONGEST / _STEP / 2)
    path = np.empty((len(at), steps + 1, 2))
    path[:, 0], ends, going = at, np.where(drawn, steps, 0), drawn.copy()
    spare = starts.order % 2 == 1
    for n in range(1, steps + 1):
        steep = np.maximum(np.hypot(*slope.T), _NO_SLOPE)
        at = at + (way * step / steep)[:, None] * slope
        path[:, n] = at
        slope = ground.slope(at)
        stop = ~(way * (_read(ground.height, at) - limit) <= 0) | ground.closed(at)
        stop |= (slope * first).sum(1) < _TURNED * np.hypot(*slope.T) * begun
        stop |= np.hypot(*slope.T) < _EASED * begun
        apart = np.append(np.inf, np.hypot(*(at[1:] - at[:-1]).T))
        stop |= spare & (apart < _CROWDED * starts.gap)
        # What stops a stroke does so a step back.
        ends[going & stop] = n - 1
        going &= ~stop
        if not going.any():
            break
    return path, ends
