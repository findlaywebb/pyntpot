"""A line drawn again as a hand would: off its perfect curve, by as much as is asked for.

Key names: `Looseness`, how loosely; `redraw_line`, one line drawn again, as the strokes it comes
to. `edge_redrawn` is the same for the edge of a wash, which stays one line, and `Draws` is where
either gets its chances from.

A line's faults are separate things, and each has a setting that works with the rest left out: it
sways, slowly; it trembles, quickly; it leaves out what is small and curves through the rest; it
rounds a corner; it is set down off its place; it starts and stops short or long; it is made in
several pulls; it is gone over twice.

It inks nothing and knows no shape, colour or brush. It runs no corner past its meeting and cuts
no dashes.

Invariants: with nothing set a line comes back as it was, point for point; a line's draws depend on
the seed and the line, never on the lines drawn with it, and each fault draws from a stream of its
own, so setting one does not redraw another; an open line keeps its two ends and a closed one stays
closed, unless a setting that says otherwise is set.
"""

import dataclasses
import math

import numpy as np
import numpy.typing as npt

from pyntpot.ink import line_geometry
from pyntpot.ink.displacement import displacement
from pyntpot.ink.keyed import keyed_rng, steady_key

#: A line is named for its generator by its points rounded to this many pixels.
_KEY_GRID_PX = 1.0
#: The most a stroke's end is short or long, as a share of the stroke.
_END_SHARE = 0.25
#: The shortest and longest pull, as shares of the length asked for, and the shortest left for last.
_PULLS, _LAST_PULL = (0.6, 1.5), 0.35
#: How far aside a pull starts from the end of the last, as a share of the gap along the line.
_ASIDE = 0.35
#: How much of a stroke a second pass covers, least and most, and the furthest a hand goes over at once.
_AGAIN, _AGAIN_REACH_PX = (0.3, 0.7), 240.0
#: The cell of the second pass's own stray, and the share of the pass it takes to leave the first.
_AGAIN_CELL_PX, _AGAIN_LEAVES = 60.0, 0.6
#: An open line's sway eases to nothing over this share of a cell, or of the line, at each end.
_EASE_CELLS, _EASE_SHARE = 0.5, 1 / 3
_EVEN_CHANCE = 0.5
_TINY = 1e-9


@dataclasses.dataclass(frozen=True, kw_only=True)
class Looseness:
    """How loosely a line is redrawn: each amount is 0, which is not at all, until it is set.

    Lengths are in pixels of the full-size picture.

    Attributes:
        sway_px: How far the line strays slowly to either side, as a root mean square: about a third
            of the line is further off than this, and none of it more than 3.7 times as far.
        sway_cell_px: How long the sway is: the line comes back over about two or three of these.
        tremor_px: How far it shakes, on the same measure.
        tremor_cell_px: How long the tremor is.
        simplify_px: Details nearer the line than this are left out, and a curve is drawn through
            what is left. Corners stay corners.
        corner_px: The length a corner is rounded over.
        shift_px: How far off its place the whole line is set down, along and across, as a
            standard deviation.
        ends_px: How far each end stops short or runs on, at most, and never over a quarter of the
            stroke. A closed line then misses its own beginning, or crosses it.
        pull_px: About how long the hand pulls before it lifts, from 0.6 to 1.5 times this. Each
            pull is a stroke of its own.
        pull_gap_px: How far a pull starts from the end of the last, at most: before it, after
            it and a little aside.
        again: The share of the strokes that are gone over a second time, 0 to 1; each pull is a
            stroke. A second pass covers a part of the stroke, up to 240 pixels of it, and lies on
            the first at one of its ends.
        again_px: How far the second pass strays from the first by its other end, on the measure of
            `sway_px`.
    """

    sway_px: float = 0.0
    sway_cell_px: float = 90.0
    tremor_px: float = 0.0
    tremor_cell_px: float = 9.0
    simplify_px: float = 0.0
    corner_px: float = 0.0
    shift_px: float = 0.0
    ends_px: float = 0.0
    pull_px: float = 0.0
    pull_gap_px: float = 2.0
    again: float = 0.0
    again_px: float = 1.2

    def __post_init__(self) -> None:
        """Refuse an amount that means nothing."""
        for name, value in dataclasses.asdict(self).items():
            if not (math.isfinite(value) and value >= 0):
                raise ValueError(f"{name} is a number of 0 or more, got {value}")
        for name in ("sway_cell_px", "tremor_cell_px"):
            if getattr(self, name) == 0:
                raise ValueError(f"{name} is over 0")
        if self.again > 1:
            raise ValueError(f"again is a share of the strokes, 0 to 1, got {self.again}")


def breaks_line(how: Looseness) -> bool:
    """Whether it can turn a line into open strokes, which the edge of a wash cannot be."""
    return how.ends_px > 0 or how.pull_px > 0 or how.again > 0


@dataclasses.dataclass(frozen=True)
class Draws:
    """The chances one line is redrawn by: a stream for each fault, and the field it strays in.

    Attributes:
        seed: The caller's seed.
        words: What names the line.
        field: What names the field it strays in and how far off it is set down. Lines given the
            same words here move together.
    """

    seed: int
    words: tuple[int | str, ...]
    field: tuple[int | str, ...]

    @classmethod
    def of(cls, line: np.ndarray, seed: int, *salt: int | str) -> "Draws":
        """The draws of a line by itself."""
        words = (*salt, *steady_key(line, _KEY_GRID_PX))
        return cls(seed, words, words)

    def rng(self, fault: str) -> np.random.Generator:
        """The generator of one fault of this line."""
        return keyed_rng(self.seed, *self.words, fault)

    def stray(self, points: np.ndarray, cell_px: float, name: str) -> np.ndarray:
        """How far these points stray in one of the line's fields, for an amount of 1."""
        seed = int(keyed_rng(self.seed, *self.field, name).integers(1 << 62))
        return displacement(points, cell_px, seed)

    def shift(self) -> np.ndarray:
        """How far off its place the line is set down, for a `shift_px` of 1."""
        return keyed_rng(self.seed, *self.field, "shift").normal(size=2)


def redraw_line(line: npt.ArrayLike, how: Looseness, *, seed: int = 0) -> list[np.ndarray]:
    """One line drawn again by hand.

    Two lines side by side do not waver together: each strays in a field of its own. To move
    many lines as one, use `warp`.

    Args:
        line: The line, `(n, 2)` in pixels. One that ends on its first point is closed.
        how: How loosely.
        seed: Another seed is another try at the same line.

    Returns:
        The strokes it comes to, in the order they are drawn: one, unless `pull_px` or `again` says
        otherwise. With nothing set, the line itself.

    Raises:
        ValueError: When the line is not `(n, 2)` or has a point that is not finite.
    """
    points = line_geometry.checked_line(line)
    return strokes_redrawn(points, how, Draws.of(points, seed))


def strokes_redrawn(line: np.ndarray, how: Looseness, draws: Draws) -> list[np.ndarray]:
    """`redraw_line` for a line already checked, by the draws given."""
    if not line_geometry.run_along(line)[-1]:  # a dot, which has no way to stray along
        return [line + how.shift_px * draws.shift()]
    closed = line_geometry.is_closed(line)
    if closed and breaks_line(how):
        line = _begun_elsewhere(line, draws.rng("start"))
    bare = _reshaped(line, how, closed=closed)
    strokes = [_strayed(bare, how, draws, "first", held=not closed)]
    if how.ends_px:
        rng = draws.rng("ends")
        strokes = [_ended(stroke, how.ends_px, rng) for stroke in strokes]
    if how.pull_px:
        rng = draws.rng("pulls")
        strokes = [pull for stroke in strokes for pull in _pulls(stroke, how, rng)]
    if how.again:
        rng = draws.rng("again")
        twice = [stroke for stroke in strokes if rng.random() < how.again]
        strokes += [_second_pass(stroke, how, draws, rng) for stroke in twice]
    if how.shift_px:
        strokes = [stroke + how.shift_px * draws.shift() for stroke in strokes]
    return strokes


def edge_redrawn(
    line: np.ndarray, how: Looseness, draws: Draws, *, held: bool = False
) -> np.ndarray:
    """A ring, or a stretch of one, redrawn as the edge of a wash, which nothing breaks.

    Args:
        line: The line, already checked.
        how: How loosely. What in it breaks a line is passed over.
        draws: The chances it is redrawn by.
        held: Whether its ends keep their places, as a stroke's do. Until they are, they stray like
            the rest of it, so stretches that meet still do when they are redrawn in one field.

    Returns:
        The line.
    """
    bare = _reshaped(line, how, closed=line_geometry.is_closed(line))
    return _strayed(bare, how, draws, "first", held=held) + how.shift_px * draws.shift()


def _begun_elsewhere(line: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    """A closed line turned to begin at one of its corners, or anywhere when it has none."""
    at = line_geometry.corners(line, closed=True) or range(len(line) - 1)
    first = at[int(rng.integers(len(at)))] % (len(line) - 1)
    return np.concatenate([line[first:-1], line[: first + 1]])


def _reshaped(line: np.ndarray, how: Looseness, *, closed: bool) -> np.ndarray:
    """A line with its small details left out and its corners rounded, as far as either is asked."""
    if how.simplify_px:
        line = line_geometry.simplified(line, how.simplify_px, closed=closed)
    if how.corner_px:
        line = line_geometry.rounded(line, how.corner_px, closed=closed)
    return line


def _strayed(
    line: np.ndarray, how: Looseness, draws: Draws, which: str, *, held: bool
) -> np.ndarray:
    """A line swayed and shaken, coming back to where it was at its ends when they are held."""
    faults = (
        ("sway", how.sway_px, how.sway_cell_px),
        ("tremor", how.tremor_px, how.tremor_cell_px),
    )
    if not any(amount for _, amount, _ in faults):
        return line
    line = line_geometry.dense(line)
    run = line_geometry.run_along(line)
    out = line.copy()
    for name, amount, cell in faults:
        push = amount * draws.stray(line, cell, f"{which} {name}")
        if held:
            ease = max(min(_EASE_CELLS * cell, _EASE_SHARE * run[-1]), _TINY)
            near = np.minimum(np.minimum(run, run[-1] - run) / ease, 1.0)
            push *= (near * near * (3 - 2 * near))[:, None]
        out += push
    return out


def _second_pass(
    line: np.ndarray, how: Looseness, draws: Draws, rng: np.random.Generator
) -> np.ndarray:
    """A part of a stroke gone over again, on the first pass at one end and leaving it by the other."""
    run = line_geometry.run_along(line)
    length = min(rng.uniform(*_AGAIN) * run[-1], _AGAIN_REACH_PX)
    start = rng.uniform(0.0, run[-1] - length)
    inside = run[(run > start) & (run < start + length)]
    part = line_geometry.points_at(line, run, np.array([start, *inside, start + length]))
    part = line_geometry.dense(part)
    gone = line_geometry.run_along(part) / max(length, _TINY)
    away = np.clip((gone if rng.random() < _EVEN_CHANCE else 1.0 - gone) / _AGAIN_LEAVES, 0.0, 1.0)
    push = how.again_px * draws.stray(part, _AGAIN_CELL_PX, "again")
    return part + push * (away * away * (3 - 2 * away))[:, None]


def _ended(line: np.ndarray, most: float, rng: np.random.Generator) -> np.ndarray:
    """A stroke with each end cut back or carried straight on."""
    most = min(most, _END_SHARE * line_geometry.run_along(line)[-1])
    for by in rng.uniform(-most, most, 2).tolist():
        run = line_geometry.run_along(line)
        inner, cut = line_geometry.points_at(
            line, run, np.array([line_geometry.CORNER_REACH_PX, -by])
        )
        if by > 0:
            away = line[0] - inner
            tip = line[0] + away * by / max(math.hypot(*away), _TINY)
            line = np.concatenate([[tip], line])
        else:
            line = np.concatenate([[cut], line[run > -by]])
        line = line[::-1]
    return line


def _pulls(line: np.ndarray, how: Looseness, rng: np.random.Generator) -> list[np.ndarray]:
    """A stroke as the pulls it is made in, each beginning about where the last ended."""
    run = line_geometry.run_along(line)
    total = float(run[-1])
    out: list[np.ndarray] = []
    start = stop = 0.0
    while stop < total and start < total:
        length = how.pull_px * rng.uniform(*_PULLS)
        stop = start + length
        if total - stop < _LAST_PULL * how.pull_px:
            stop = total
        inside = run[(run > start) & (run < stop)]
        pull = line_geometry.points_at(line, run, np.concatenate([[start], inside, [stop]]))
        miss, aside = rng.uniform(-how.pull_gap_px, how.pull_gap_px, 2)
        out.append(_set_aside(pull, _ASIDE * aside) if out else pull)
        # Never back past the middle of the pull just made, however wide the gap.
        start = max(stop + miss, start + length / 2)
    return out or [line]


def _set_aside(line: np.ndarray, by: float) -> np.ndarray:
    """A pull whose start is off to one side and comes back to the line over its first third."""
    way = line[1] - line[0]
    across = np.array([-way[1], way[0]]) / max(math.hypot(*way), _TINY)
    run = line_geometry.run_along(line)
    share = np.clip(1.0 - 3.0 * run / max(run[-1], _TINY), 0.0, 1.0)
    return line + across * by * share[:, None]
