"""Three ways to break a wash that a brush has not: salt, a resist and spatter.

Key functions: `salt`, crystals dropped on a wet wash, which drink the pigment into pale stars;
`resist`, marks of masking fluid or wax that keep a wash off the paper; `spatter`, paint flicked
from a brush, as a coverage mask for `wash`.

`salt` and `resist` take a density and return another. They lay no pigment and know nothing of
the wash the density came from, so one may be used on several washes together.

Invariants: the arrays given are not changed; bare paper stays bare; each crystal draws from a
generator of its own, so one more moves none of the others.
"""

import math

import numpy as np

from pyntpot.ink.checks import checked
from pyntpot.ink.keyed import keyed_rng
from pyntpot.ink.noise import F32, smoothstep
from pyntpot.ink.sheet import Sheet

#: A pixel with more pigment than this has paint for a crystal to lie on.
_PAINTED = 0.05
#: A crystal's size, as shares of the size asked for, and the fewest and most rays it has.
_CRYSTAL, _RAYS = (0.6, 1.4), (9, 15)
#: How far from its centre a crystal is worked, in its own size: beyond it, the star has died away.
_CRYSTAL_ROOM = 3.0
#: How soft the step is from paper a resist holds to paper it does not, as a share of the sheet.
_GRIP_STEP = 0.15
#: How many steps the paper's heights are ranked by.
_RANKS = 257
#: Above 1, most drops are small.
_SMALL_DROPS = 2.2


def salt(
    dens: np.ndarray,
    sheet: Sheet,
    *,
    count: int,
    size_px: float,
    seed: int = 0,
    lift: float = 0.75,
) -> np.ndarray:
    """A wash with salt dropped on it: pale, ragged stars, each in a faint dark ring.

    The stars keep their number and their size at another `Sheet.scale`, but not
    their places: a crystal picks one of the painted pixels, and a proof has others.

    Args:
        dens: The wash's density, `(h, w)`.
        sheet: The paper's noise fields, whose fine one frays the stars.
        count: How many crystals fall, each on a painted pixel.
        size_px: A crystal's radius in full-size pixels, more or less: from 0.6 to
            1.4 times this.
        seed: The seed the crystals are scattered from.
        lift: The share of the pigment gone from the middle of a star.

    Returns:
        A new density, in 0 to 1.

    Raises:
        ValueError: When the density is not the sheet's shape, or a number is
            out of its range.
    """
    checked("dens", dens, (sheet.h, sheet.w))
    checked("count", count)
    if not 0 < size_px < math.inf:
        raise ValueError(f"size_px is over 0, got {size_px}")
    _share("lift", lift)
    out = np.array(dens, F32)
    ys, xs = np.nonzero(dens > _PAINTED)
    if not len(ys):
        return out
    ring = np.zeros_like(out)
    for nth, pick in enumerate(keyed_rng(seed, "salt").integers(0, len(ys), count)):
        own = keyed_rng(seed, nth)
        radius = size_px * own.uniform(*_CRYSTAL) * sheet.scale
        box, dx, dy = _around((xs[pick], ys[pick]), math.ceil(_CRYSTAL_ROOM * radius), out.shape)
        away = np.hypot(dx, dy)
        star = _star(np.arctan2(dy, dx), radius, own) * (1.0 + 1.6 * (sheet.fine[box] - 0.5))
        out[box] *= 1.0 - lift * np.exp(-1.6 * (away / star) ** 2)
        pushed = np.exp(-(((away / radius - 1.0) / 0.3) ** 2))
        # The strongest ring, not their product: crystals close together share one, and a
        # wash salted all over is lifted, not darkened.
        np.maximum(ring[box], pushed, out=ring[box])
    out *= 1.0 + 0.35 * lift * ring
    return np.clip(out, 0.0, 1.0, out=out)


def _star(turn: np.ndarray, radius: float, rng: np.random.Generator) -> np.ndarray:
    """How far a crystal's star reaches at each angle: a small heart and uneven rays."""
    count = int(rng.integers(_RAYS[0], _RAYS[1] + 1))
    lean = rng.random() * count + rng.uniform(-0.3, 0.3, count)
    rays = (np.arange(count) + lean) * math.tau / count
    long = rng.uniform(0.35, 1.0, count)
    facing = np.maximum(np.cos(turn[..., None] - rays), 0.0) ** 14
    return radius * (0.25 + 0.75 * (long * facing).max(axis=-1))


def resist(dens: np.ndarray, cover: np.ndarray, sheet: Sheet, *, grip: float = 1.0) -> np.ndarray:
    """A wash kept off the paper by marks laid before it.

    Masking fluid fills the paper and keeps every pore of it white. A candle
    rubbed across touches only its high places, so the wash runs into the rest
    and the marks come out broken. They are one thing here, more or less of it.

    Args:
        dens: The wash's density, `(h, w)`.
        cover: The marks, `(h, w)` in 0 to 1; more than 1 counts as 1.
        sheet: The paper's noise fields, whose tooth the wax catches on.
        grip: How much of the paper the marks hold, highest first: 1 is masking
            fluid, about a half is a candle, and 0 holds nothing.

    Returns:
        A new density, unchanged off the marks.

    Raises:
        ValueError: When an array is not the sheet's shape, or the grip is not
            in 0 to 1.
    """
    checked("dens", dens, (sheet.h, sheet.w))
    cover = np.minimum(checked("cover", cover, (sheet.h, sheet.w)), F32(1.0))
    _share("grip", grip)
    steps = np.linspace(0.0, 1.0, _RANKS)
    # The share of the sheet that lies lower than each pixel, so a grip means the same on any paper.
    rank = np.interp(sheet.paper, np.quantile(sheet.paper, steps), steps)
    level = grip * (1.0 + _GRIP_STEP) - _GRIP_STEP / 2
    held = smoothstep(level - (1.0 - rank), _GRIP_STEP)
    return (dens * (1.0 - cover * held)).astype(F32)


def spatter(
    *,
    w: int,
    h: int,
    count: int,
    size_px: tuple[float, float],
    seed: int = 0,
    at: np.ndarray | None = None,
) -> np.ndarray:
    """Paint flicked from a brush: a coverage mask of drops, most of them small.

    Args:
        w: The mask's width, in render pixels.
        h: The mask's height, in render pixels.
        count: How many drops fall. Two may land on each other and read as one.
        size_px: The smallest and the largest radius, in render pixels.
        seed: The seed the drops are scattered from.
        at: How likely a drop is to land at each pixel, `(h, w)`; anywhere alike
            when not given.

    Returns:
        Coverage in 0 to 1, for `wash`.

    Raises:
        ValueError: When the sizes are not over 0 or not in order, the count is
            under 0, or the field is of another shape, negative or 0 everywhere.
    """
    low, high = size_px
    if not 0 < low <= high < math.inf:
        raise ValueError(f"size_px is (smallest, largest), both over 0, got {size_px}")
    checked("count", count)
    rng = np.random.default_rng(seed)
    radii = low * (high / low) ** (rng.random(count) ** _SMALL_DROPS)
    if at is None:
        spots = rng.random((count, 2)) * (w, h)
    else:
        spots = _spots(checked("at", at, (h, w)), count, rng)
    lean = rng.random((count, 2)) * math.tau
    out = np.zeros((h, w), F32)
    for (x, y), radius, (two, three) in zip(
        spots.tolist(), radii.tolist(), lean.tolist(), strict=True
    ):
        box, dx, dy = _around((x, y), math.ceil(1.2 * radius) + 1, out.shape)
        turn = np.arctan2(dy, dx)
        edge = radius * (1.0 + 0.12 * np.cos(2 * turn + two) + 0.06 * np.cos(3 * turn + three))
        drop = np.clip(edge - np.hypot(dx, dy) + 0.5, 0.0, 1.0)
        out[box] = np.maximum(out[box], drop)
    return out


def _spots(at: np.ndarray, count: int, rng: np.random.Generator) -> np.ndarray:
    """Where drops fall, as x and y, drawn in proportion to a field."""
    so_far = np.cumsum(at.ravel(), dtype=np.float64)
    if so_far[-1] <= 0:
        raise ValueError("at is 0 everywhere, so no drop can fall")
    spot = np.searchsorted(so_far, rng.random(count) * so_far[-1], side="right")
    return np.stack([spot % at.shape[1], spot // at.shape[1]], axis=1).astype(np.float64)


def _around(
    at: tuple[float, float], room: int, shape: tuple[int, ...]
) -> tuple[tuple[slice, slice], np.ndarray, np.ndarray]:
    """The box round a point that lies on the plate, and each pixel's x and y from the point."""
    x, y = at
    rows = np.arange(max(int(y) - room, 0), min(int(y) + room + 1, shape[0]))
    columns = np.arange(max(int(x) - room, 0), min(int(x) + room + 1, shape[1]))
    box = (slice(rows[0], rows[-1] + 1), slice(columns[0], columns[-1] + 1))
    return box, columns[None] - x, rows[:, None] - y


def _share(name: str, value: float) -> None:
    """Refuse a share that is not in 0 to 1."""
    if not 0.0 <= value <= 1.0:
        raise ValueError(f"{name} is 0 to 1, got {value}")
