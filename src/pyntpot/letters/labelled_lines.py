"""Lines with words on them: an axis with its ticks and labels, a scale bar, a leader.

Key names: `axis`, along any path; `scale_bar`; `leader`, from a note to what it names; each gives
`LabelledLines`, the strokes apart from the words. `TickStyle` says how ticks and labels stand, and
`Turned` which way a label reads.

They ink nothing and write nothing. They work out where a value falls, how far its tick reaches and
where its label sits, and hand back lines for `ruled` and `ink_lines` and settings for `write_over`:
the pen, the ink and the face are the caller's. They choose no values to label. They know no sheet
and work at full size: `LabelledLines.scaled` is for a larger one.

Invariants: a label's place does not depend on how wide it is; the labels of one axis stand on one
baseline, by the tallest of them in the face they name, or by 0.7 of the type size when they name
none, because a `Hand` writes those in a face of its own; a turned label is never upside down; the setting given as a pattern is never changed.
"""

import dataclasses
import itertools
import math
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Literal, Self

import numpy as np

from pyntpot.ink.polyline import Point
from pyntpot.letters.glyph_run import measure_setting
from pyntpot.letters.setting import Align, Setting

Turned = Literal["level", "along", "across"]
"""Which way a label reads: `"level"` with the page, `"along"` its axis or `"across"` it."""

#: The height of a figure or a capital in the print hand, as a share of the type size.
_CAPITAL = 0.7
#: The gap from a tick's end to its label, as a share of the type size, when none is asked for.
_GAP = 0.35
#: A small tick's length beside a full one's.
_SMALL = 0.55
#: How far sideways a tick has to point for a level label to start or end at it.
_SIDEWAYS = 0.4
#: How far a line is from upright, as a cosine, before it reads left to right, not up the page.
_UPRIGHT = 0.02
#: How far either side of a point its path's direction is read, in pixels.
_REACH_PX = 0.5
#: How far apart the points of a label's own path are, in type sizes.
_LABEL_STEP = 0.25
#: The strokes that fill a scale bar's cells are this far apart, in pixels.
_FILL_PX = 0.8
#: How far past the end of its path a distance may be, in pixels: a rounding error's worth.
_SLACK_PX = 1e-3
#: The points of a bent leader.
_BEND_POINTS = 17
#: The fewest points of a path, and the fewest ticks of a scale bar.
_ENDS = 2
#: A path is rows of `(x, y)`.
_PLANE = 2


@dataclass(frozen=True)
class LabelledLines:
    """The strokes of a piece of chart furniture, and its words.

    The strokes are in three lists because a draughtsman takes a pen to each.

    Attributes:
        rules: The long lines: an axis, a bar's outline, a leader.
        ticks: The ticks, each drawn away from its line.
        fill: The strokes that fill a scale bar's cells.
        words: The labels.
    """

    rules: list[np.ndarray]
    ticks: list[np.ndarray]
    fill: list[np.ndarray]
    words: list[Setting]

    @property
    def lines(self) -> list[np.ndarray]:
        """Every stroke: the rules, the ticks, then the fill."""
        return self.rules + self.ticks + self.fill

    def scaled(self, k: float) -> Self:
        """The same on a picture `k` times the size: every position, and the type size."""
        return dataclasses.replace(
            self,
            rules=[line * k for line in self.rules],
            ticks=[line * k for line in self.ticks],
            fill=[line * k for line in self.fill],
            words=[_scaled(setting, k) for setting in self.words],
        )


@dataclass(frozen=True, kw_only=True)
class TickStyle:
    """How the ticks and labels of an axis stand.

    Attributes:
        side: 1 for the right of the way the axis runs, with y down, and -1 for the left: an axis
            drawn from left to right has its ticks below at 1.
        tick_px: How long a tick is. 0 draws none.
        gap_px: From the end of a full tick to the near side of its label; under 0 sets the label back between
            the ticks. None is 0.35 of the type size.
        turned: Which way the labels read.
    """

    side: Literal[1, -1] = 1
    tick_px: float = 8.0
    gap_px: float | None = None
    turned: Turned = "level"


#: A scale bar's labels stand over it.
_OVER_A_BAR = TickStyle(side=-1, tick_px=4.0)


def axis(
    labels: Sequence[tuple[float, str]],
    along: np.ndarray | Sequence[Point],
    words: float | Setting,
    *,
    ticks_at: Sequence[float] | None = None,
    style: TickStyle | None = None,
) -> LabelledLines:
    """An axis along any path: its line, a tick at each value and a label at its tick.

    Args:
        labels: A distance along the path and a text, for each. One with an empty text is a small tick,
            0.55 as long as the others.
        along: The axis, `(n, 2)` points: straight, bent or round.
        words: The type size, or a setting to take everything but the text, the place and the
            alignment from.
        ticks_at: Distances along the path to put full ticks at, in place of one at each label: names
            between month boundaries are labels at the middles and ticks at the boundaries.
        style: How ticks and labels stand; None is `TickStyle()`.

    Returns:
        The axis as one rule, its ticks and its words.

    Raises:
        ValueError: When the path is not two points or more with a length, a distance is off it, or the
            face that `words` names cannot set a label.
    """
    stand = TickStyle() if style is None else style
    path = _Path(along)
    pattern = words if isinstance(words, Setting) else Setting("", words, anchor=(0.0, 0.0))
    full = [at for at, text in labels if text] if ticks_at is None else list(ticks_at)
    lengths = [(at, 1.0) for at in full] + [(at, _SMALL) for at, text in labels if not text]
    ticks = []
    for at, share in lengths:
        foot, out = path.foot(at, stand.side)
        if stand.tick_px:
            ticks.append(np.stack([foot, foot + out * stand.tick_px * share]))
    tall = _tall(pattern, [text for _, text in labels if text])
    written = [_label(text, path, at, pattern, stand, tall) for at, text in labels if text]
    return LabelledLines([path.points.copy()], ticks, [], written)


def scale_bar(
    labels: Sequence[tuple[float, str]],
    at: Point,
    words: float | Setting,
    *,
    ticks_at: Sequence[float] | None = None,
    height_px: float = 6.0,
    style: TickStyle | None = None,
) -> LabelledLines:
    """A level bar cut into cells, every other one filled.

    Args:
        labels: A distance along the bar and a text, for each, as `axis` takes them.
        at: Where a distance of 0 falls, on the edge of the bar that the ticks stand on.
        words: The type size, or a setting as `axis` takes one.
        ticks_at: Where the cells end, in place of at each label: "1 km" can sit between two.
        height_px: How deep the bar is, away from its labels.
        style: How ticks and labels stand; None is short ticks and level labels over the bar.

    Returns:
        The bar's outline and the ends of its cells as rules, its ticks, the strokes that fill the first cell
        and every other after it, and its words.

    Raises:
        ValueError: When there are fewer than two ticks, or a distance is under 0.
    """
    stand = _OVER_A_BAR if style is None else style
    full = [d for d, text in labels if text] if ticks_at is None else ticks_at
    ends = sorted(full)
    if len(ends) < _ENDS or ends[0] == ends[-1]:
        raise ValueError("a scale bar runs from its first tick to its last, and needs both")
    x, y = at
    far = y - stand.side * height_px
    last = max(ends[-1], *(d for d, _ in labels)) if labels else ends[-1]
    marked = axis(labels, [(x, y), (x + last, y)], words, ticks_at=ends, style=stand)
    rails = [np.array([[x + ends[0], v], [x + ends[-1], v]], np.float64) for v in (y, far)]
    uprights = [np.array([[x + end, y], [x + end, far]], np.float64) for end in ends]
    count = max(math.ceil(height_px / _FILL_PX), 1)
    fill = [
        np.array([[x + a, v], [x + b, v]], np.float64)
        for a, b in list(itertools.pairwise(ends))[::2]
        for v in np.linspace(y, far, count + 1)[1:-1]
    ]
    return dataclasses.replace(marked, rules=rails + uprights, fill=fill)


def leader(
    words: Setting, to: Point, *, gap_px: float = 5.0, bend_px: float = 0.0
) -> LabelledLines:
    """A line from a note to what it names.

    The line leaves the side that the words are aligned on, halfway up them: align a note at its `"start"`
    to lead off to its left and at its `"end"` to its right. One aligned on its `"middle"` is led off from
    above or below, whichever faces `to`.

    Args:
        words: The note, set from an anchor. It is given back as it is.
        to: What the line leads to. Give it to `arrow` for a head.
        gap_px: The paper between the words and the line.
        bend_px: How far the line bows from the straight at its middle, to the right of its way to `to` with
            y down.

    Returns:
        The line as one rule, and the note.

    Raises:
        ValueError: When the note is set along a path, or the line would have no length.
    """
    if words.anchor is None:
        raise ValueError("a leader starts from words set from an anchor, and these follow a path")
    x, y = words.anchor
    capital = _tall(words, words.lines[:1] or (words.text,))
    match words.align:
        case "start":
            start = np.array([x - gap_px, y - capital / 2])
        case "end":
            start = np.array([x + gap_px, y - capital / 2])
        case "middle":
            above = to[1] < y - capital / 2
            start = np.array([x, y - capital - gap_px if above else y + capital / 2 + gap_px])
    way = np.array(to, np.float64) - start
    length = math.hypot(*way)
    if length == 0:
        raise ValueError("a leader of no length leads nowhere")
    share = np.linspace(0, 1, _BEND_POINTS if bend_px else _ENDS)
    bow = np.outer(4 * bend_px * share * (1 - share), _right(way / length))
    return LabelledLines([start + np.outer(share, way) + bow], [], [], [words])


class _Path:
    """An axis's path, read by the distance along it."""

    def __init__(self, along: np.ndarray | Sequence[Point]) -> None:
        points = np.asarray(along, np.float64)
        if points.ndim != _PLANE or points.shape[1] != _PLANE or len(points) < _ENDS:
            raise ValueError(f"an axis is (n, 2) points, two or more, got shape {points.shape}")
        self.points = points
        self._run = np.append(0.0, np.cumsum(np.hypot(*np.diff(points, axis=0).T)))
        self.length = float(self._run[-1])
        if not 0 < self.length < math.inf:
            raise ValueError("an axis needs a length, and finite points")

    def at(self, distance: np.ndarray | float) -> np.ndarray:
        """The point or points at a distance, run on straight past either end."""
        held = np.clip(distance, 0, self.length)
        on = np.stack([np.interp(held, self._run, self.points[:, k]) for k in (0, 1)], axis=-1)
        first, last = (self._way(np.array([end]))[0] for end in (0.0, self.length))
        past = np.asarray(distance - held)[..., None]
        return on + np.minimum(past, 0) * first + np.maximum(past, 0) * last

    def _way(self, distance: np.ndarray) -> np.ndarray:
        """The path's direction at each distance."""
        ends = [np.clip(distance + step, 0, self.length) for step in (-_REACH_PX, _REACH_PX)]
        back, on = (
            np.stack([np.interp(end, self._run, self.points[:, k]) for k in (0, 1)], axis=-1)
            for end in ends
        )
        way = on - back
        return way / np.maximum(np.hypot(*way.T), 1e-9)[:, None]

    def way(self, distance: float) -> np.ndarray:
        """The path's direction at one distance."""
        return self._way(np.array([distance]))[0]

    def beside(self, distance: np.ndarray, off: float) -> np.ndarray:
        """The path `off` to its right, at each distance."""
        return self.at(distance) + off * _right(self._way(distance))

    def foot(self, distance: float, side: int) -> tuple[np.ndarray, np.ndarray]:
        """Where a tick stands, and the way it points."""
        if not -_SLACK_PX <= distance <= self.length + _SLACK_PX:
            raise ValueError(f"{distance} is off an axis {self.length:g} long")
        return self.at(distance), side * _right(self.way(distance))


def _right(way: np.ndarray) -> np.ndarray:
    """The direction to the right of a way, with y down."""
    return np.stack([-way[..., 1], way[..., 0]], axis=-1)


def _reads(way: np.ndarray) -> bool:
    """Whether words along a way read left to right, or up the page where it is upright."""
    return bool(way[1] < 0) if abs(way[0]) < _UPRIGHT else bool(way[0] > 0)


def _tall(pattern: Setting, texts: Sequence[str]) -> float:
    """How tall the tallest of some texts stands in the pattern's face."""
    if not pattern.face or not texts:
        return _CAPITAL * pattern.size
    settings = [dataclasses.replace(pattern, text=text, lines=()) for text in texts]
    return max(measure_setting(setting)[1] for setting in settings)


def _label(
    text: str, path: _Path, at: float, pattern: Setting, stand: TickStyle, capital: float
) -> Setting:
    """One label at its tick, by the height of the axis's tallest."""
    foot, out = path.foot(at, stand.side)
    size = pattern.size
    off = stand.tick_px + (_GAP * size if stand.gap_px is None else stand.gap_px)
    if stand.turned == "level":
        # Under its tick a label hangs by its capitals, over it it stands on its baseline, and beside it
        # it is halfway: the way the tick points gives all three and everything between.
        spot = foot + off * out + (0, capital * (1 + out[1]) / 2)
        align: Align = "middle"
        if abs(out[0]) > _SIDEWAYS:
            align = "start" if out[0] > 0 else "end"
        return _set(pattern, text, align, anchor=(float(spot[0]), float(spot[1])))
    # Room for every letter at its widest: a text longer than its path would not be centred on it.
    spaces = text.count(" ") * max(pattern.word_space, 0)
    room = (len(text) * (1 + max(pattern.tracking, 0)) + spaces + 1) * size
    if stand.turned == "across":
        reads = _reads(out)
        way = out if reads else -out
        near = foot + off * out - capital / 2 * -_right(way)
        ends = (near, near + room * way) if reads else (near - room * way, near)
        return _set(pattern, text, "start" if reads else "end", path=np.stack(ends))
    reads = _reads(path.way(at))
    # Letters stand to the left of the way they read. Where that is towards the axis, the
    # baseline is a capital's height further out.
    outward = reads == (stand.side < 0)
    spots = np.linspace(-room / 2, room / 2, max(math.ceil(room / (_LABEL_STEP * size)), 1) + 1)
    line = path.beside(at + spots, stand.side * (off if outward else off + capital))
    return _set(pattern, text, "middle", path=line if reads else line[::-1])


def _set(
    pattern: Setting,
    text: str,
    align: Align,
    *,
    anchor: Point | None = None,
    path: np.ndarray | None = None,
) -> Setting:
    """The pattern with a text and a place of its own."""
    return dataclasses.replace(pattern, text=text, align=align, anchor=anchor, path=path, lines=())


def _scaled(setting: Setting, k: float) -> Setting:
    """A setting at `k` times the size, in its place on a picture as much larger."""
    if setting.anchor is not None:
        x, y = setting.anchor
        return dataclasses.replace(setting, size=setting.size * k, anchor=(x * k, y * k))
    return dataclasses.replace(setting, size=setting.size * k, path=np.array(setting.path) * k)
