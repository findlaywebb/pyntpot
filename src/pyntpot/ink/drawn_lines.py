"""Lines drawn against a straightedge, and lines broken into dashes and dots.

Key functions: `ruled`, a straight line as a hand rules it; `dashes`, a line cut to a repeating
pattern; `bends`, the slow noise that a ruled line strays by.

They ink nothing: both take lines and give lines, for `ink_lines` or for anything else that takes
points. They know no sheet and work at full size.

Invariants: a line comes out the same whichever others it is drawn with, save that a line given
twice is drawn differently the second time; no input is changed.
"""

import math
from collections import Counter
from collections.abc import Sequence

import numpy as np

from pyntpot.ink.keyed import keyed_rng, line_key
from pyntpot.ink.polyline import Point

#: A line is named for its generator by its points rounded to this many pixels.
_KEY_GRID_PX = 0.25
#: How far a ruled line strays between its ends: how far apart its bends are, and how deep.
_STRAYS = ((90.0, 0.28), (11.0, 0.07))
#: The most of a run that its ends may miss by.
_MOST_MISSED = 0.15
#: How far apart a ruled line's points are.
_STEP_PX = 2.0
#: A run under this is no run.
_NONE = 1e-9
#: A dash with no more than this of it on a line only touches the line. It is well over what adding up
#: a long line's dashes leaves in the last bits.
_TOUCH_PX = 1e-6
#: A pattern is taken in pairs: a dash and a gap.
_PAIR = 2


def ruled(
    lines: Sequence[np.ndarray | Sequence[Point]],
    *,
    over_px: float = 2.0,
    slack_px: float = 0.35,
    seed: int = 0,
) -> list[np.ndarray]:
    """Lines as a hand rules them against a straightedge, a stroke for each straight run.

    A ruled line is not a perfect one: it starts a little before its corner or stops a
    little after it, or falls short; the edge is set down a hair off; and the pen strays
    about a quarter of a pixel along it.

    Args:
        lines: The lines, each `(n, 2)` points. One with corners is a stroke from each to the next.
        over_px: About how far an end runs over or falls short.
        slack_px: About how far an end lies to one side.
        seed: The seed.

    Returns:
        The strokes, in order, each `(n, 2)` points. No end is out by more than 0.15 of
        its run either way, so a tick stays a tick.
    """
    seen: Counter[tuple[int, int]] = Counter()
    strokes = []
    for line in lines:
        points = np.asarray(line, np.float64)
        for k in range(len(points) - 1):
            run = points[k : k + 2]
            if math.dist(*run) > _NONE:
                key = line_key(run, _KEY_GRID_PX)
                rng = keyed_rng(seed, "ruled", *key, seen[key])
                strokes.append(_against_an_edge(run, over_px, slack_px, rng))
                seen[key] += 1
    return strokes


def _against_an_edge(
    run: np.ndarray, over_px: float, slack_px: float, rng: np.random.Generator
) -> np.ndarray:
    """One run as a stroke: its ends missed a little, and a slight stray between them."""
    length = math.dist(*run)
    way = (run[1] - run[0]) / length
    aside = np.array([-way[1], way[0]])
    most = _MOST_MISSED * length
    over = np.clip(rng.normal(0.1, 0.5, 2) * over_px, -most, most)
    slack = np.clip(rng.normal(0.0, 1.0, 2) * slack_px, -most, most)
    ends = run + np.outer([-over[0], over[1]], way) + np.outer(slack, aside)
    share = np.linspace(0, 1, max(math.ceil(length / _STEP_PX), 1) + 1)
    stray = np.zeros(len(share))
    for bend, deep in _STRAYS:
        # No deeper than the run is long for its bends, so that a tick is straight.
        stray += min(deep, deep * length / bend) * bends(share * length / bend, rng)
    return ends[0] + np.outer(share, ends[1] - ends[0]) + np.outer(stray, aside)


def bends(at: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    """Smooth noise from -1 to 1 at ascending places from 0, a new value at every whole number."""
    values = rng.uniform(-1, 1, math.floor(at[-1]) + 2)
    cell = np.floor(at).astype(np.intp)
    share = at - cell
    share = share * share * (3 - 2 * share)
    return values[cell] + (values[cell + 1] - values[cell]) * share


def dashes(
    lines: Sequence[np.ndarray | Sequence[Point]],
    *,
    pattern_px: Sequence[float] = (0.0, 6.0),
    start_px: float = 0.0,
    vary: float = 0.1,
    seed: int = 0,
) -> list[np.ndarray]:
    """Lines cut to a repeating pattern of dashes and gaps.

    Args:
        lines: The lines, each `(n, 2)` points.
        pattern_px: The lengths of a dash, a gap, a dash and so on, over and over. An odd number of
            them is taken twice over, as SVG's `stroke-dasharray` is. A dash of 0 is a dot: a
            line of one point, which a `Pen` inks as wide as it is.
        start_px: How far into the pattern a line starts, as SVG's `stroke-dashoffset`.
        vary: How far each length strays from the pattern, as a share; 0 cuts to it exactly.
        seed: The seed the straying is drawn from.

    Returns:
        The dashes of every line in order, each `(n, 2)` points that keep the line's own bends. One that
        only touches an end of its line, where a gap stops or starts, is not among them; a dot that
        stands there is.

    Raises:
        ValueError: When a length is under 0 or not finite, when they are all 0, or when `vary` is not
            from 0 to under 1.
    """
    pattern = np.array(pattern_px, np.float64)
    if not np.isfinite(pattern).all() or (pattern < 0).any() or not pattern.sum() > 0:
        raise ValueError(f"pattern_px has to be 0 or more and not all 0, got {tuple(pattern_px)}")
    if not 0 <= vary < 1:
        raise ValueError(f"vary is {vary}, and has to be from 0 to under 1")
    if len(pattern) % _PAIR:
        pattern = np.tile(pattern, 2)
    seen: Counter[tuple[int, int]] = Counter()
    cut = []
    for line in lines:
        points = np.asarray(line, np.float64)
        key = line_key(points, _KEY_GRID_PX)
        rng = keyed_rng(seed, "dashes", *key, seen[key])
        seen[key] += 1
        cut += _broken(points, pattern, start_px % pattern.sum(), (vary, rng))
    return cut


def _broken(
    points: np.ndarray,
    pattern: np.ndarray,
    start_px: float,
    straying: tuple[float, np.random.Generator],
) -> list[np.ndarray]:
    """One line's dashes."""
    if not len(points):
        return []
    vary, rng = straying
    run = np.append(0.0, np.cumsum(np.hypot(*np.diff(points, axis=0).T)))
    times = math.ceil((run[-1] + start_px) / (pattern.sum() * (1 - vary))) + 1
    lengths = np.tile(pattern, times)
    lengths *= 1 + vary * rng.uniform(-1, 1, len(lengths))
    ends = np.cumsum(lengths) - start_px
    out = []
    for begins, stops in zip((ends - lengths)[::2], ends[::2], strict=True):
        if not _shows(begins, stops, run[-1]):
            continue
        a, b = (min(max(end, 0.0), run[-1]) for end in (begins, stops))
        at = [a] if a == b else [a, *run[(run > a) & (run < b)], b]
        out.append(np.stack([np.interp(at, run, points[:, k]) for k in (0, 1)], axis=1))
    return out


def _shows(begins: float, stops: float, length: float) -> bool:
    """Whether a dash is on a line of this length, and does not only touch one of its ends."""
    if stops - begins <= _TOUCH_PX:  # a dot, which may stand on an end
        return begins >= -_TOUCH_PX and stops <= length + _TOUCH_PX
    if length <= _TOUCH_PX:
        return begins <= _TOUCH_PX < stops
    return min(stops, length) - max(begins, 0.0) > _TOUCH_PX
