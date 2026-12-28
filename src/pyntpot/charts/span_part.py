"""Spans: reigns, ministries or voyages as boxes along a strip, each with its name.

Key type: `Spans`.

It works in full-size pixels and draws nothing. It gives no figures: an `Axis` on the same measure does.

Invariants: a box runs from its start to its end; a name is in its box, or beside, under or over it where it does not
fit, and never over another box when there is anywhere else for it.
"""

from collections.abc import Sequence
from dataclasses import dataclass, replace
from itertools import pairwise

import numpy as np
import numpy.typing as npt

from pyntpot.charts.columns import read_column
from pyntpot.charts.drawn import Coloured, Drawn, Inked
from pyntpot.charts.manner import Manner
from pyntpot.charts.places import Panel
from pyntpot.charts.table_checks import as_long_as, none_missing, not_empty
from pyntpot.ink import Box
from pyntpot.letters import Setting, measure_setting

#: A name's size, in figures' sizes, and the least share of it a name is shrunk to before it leaves its box.
_NAME, _LEAST = 1.15, 0.68
#: A row's boxes take up this share of its height; the rest is the paper between two rows.
_ROW_FULL = 0.70
#: The paper at each end of a name in its box, and between a box and a name outside it, in type sizes.
_ROOM, _AWAY = 0.25, 0.35
#: How far past the panel's edge a span is taken to go on, as a share of the panel.
_CUT = 1e-6
#: How far one box may run over the next on its level, in pixels.
_LAP_PX = 0.5
#: The largest name a box holds, as a share of the box's height.
_TALLEST = 0.70


@dataclass(frozen=True, eq=False)
class Spans:
    """Stretches of the measure across a panel, each a box with a name, on two levels by turns.

    One that began before the panel or goes on after it is cut at the panel's edge, and left open there. So is one
    with no end, which still runs: it goes on to the edge, the way that the others go or that the measure grows.

    Attributes:
        on: The panel. Its measure up is not read: the levels share out its height.
        names: What each is called; empty for no name.
        starts: Where each begins.
        ends: Where each ends; None, NaN or an empty date for one that has not ended.
        colours: The colours, taken in turn; None is the manner's pots.
        levels: How many rows the boxes stand on by turns, the first at the top: more of them where three or more
            go on at once.

    Raises:
        ValueError: When the columns are empty or not of one length, a start is missing, a span is wholly off the panel, or one
            lies over another on its level.
    """

    on: Panel
    names: Sequence[str]
    starts: npt.ArrayLike | Sequence[str]
    ends: npt.ArrayLike | Sequence[str]
    colours: Sequence[str] | None = None
    levels: int = 2

    def __post_init__(self) -> None:
        """Refuse a table that is not of spans on this panel."""
        starts, ends = (
            np.atleast_1d(read_column(self.starts)),
            np.atleast_1d(read_column(self.ends)),
        )
        as_long_as("Spans", names=self.names, starts=starts, ends=ends)
        not_empty("Spans", "starts", starts)
        none_missing("Spans", "starts", starts, self.on.across)
        shares = np.sort(self._shares(), axis=0)
        off = np.flatnonzero((shares[1] <= 0) | (shares[0] >= 1))
        if len(off):
            row, (first, last) = int(off[0]), self.on.across.value([0.0, 1.0])
            end = f"to {ends[row]}" if np.isfinite(self._shares()[1][row]) else "with no end"
            raise ValueError(
                f"Spans: row {row} runs from {starts[row]} {end}, and the panel from {first} to {last}"
            )

        boxes = self.boxes()
        for level in range(self.levels):
            rows = sorted(range(level, len(boxes), self.levels), key=lambda row: boxes[row][0])
            for one, other in pairwise(rows):
                if boxes[one][2] - boxes[other][0] > _LAP_PX:
                    raise ValueError(
                        f"Spans: rows {min(one, other)} and {max(one, other)} are on one level and one lies over the "
                        f"other: levels is {self.levels}, and has to be more"
                    )

    def _shares(self) -> np.ndarray:
        """How far along the panel each begins and ends, `(2, n)`; one that has not ended is without end."""
        measure = self.on.across
        begin, end = (np.atleast_1d(measure.share(side)) for side in (self.starts, self.ends))
        first, last = measure.value([0.0, 1.0])
        onward = np.sign(np.nansum(end - begin)) or (1 if last > first else -1)
        return np.stack([begin, np.where(np.isnan(end), onward * np.inf, end)])

    def boxes(self) -> list[Box]:
        """Each span's box as far as the panel goes: left, top, right and bottom, in full-size pixels."""
        left, top, right, bottom = self.on.box
        shares = np.clip(self._shares(), 0, 1)
        begin, end = (left + share * (right - left) for share in shares)
        row = (bottom - top) / (self.levels - 1 + _ROW_FULL)
        tops = [top + row * (n % self.levels) for n in range(len(begin))]
        return [
            (float(min(a, b)), t, float(max(a, b)), t + _ROW_FULL * row)
            for a, b, t in zip(begin, end, tops, strict=True)
        ]

    def drawn(self, manner: Manner) -> Drawn:
        """The boxes, light at the top left and heavy at the foot, and the names."""
        boxes = self.boxes()
        pots = manner.pots if self.colours is None else tuple(self.colours)
        rings = [np.array([(a, b), (c, b), (c, d), (a, d)]) for a, b, c, d in boxes]
        used = [pots[n % len(pots)] for n in range(len(rings))]
        colours = [
            Coloured([r for r, own in zip(rings, used, strict=True) if own == pot], pot, solid=True)
            for pot in dict.fromkeys(used)
        ]
        shares = np.sort(self._shares(), axis=0)
        begins, ends = shares[0] >= -_CUT, shares[1] <= 1 + _CUT
        light = [ring[[0, 1]] for ring in rings]
        light += [ring[[0, 3]] for ring, there in zip(rings, begins, strict=True) if there]
        heavy = [ring[[3, 2]] for ring in rings]
        heavy += [ring[[1, 2]] for ring, there in zip(rings, ends, strict=True) if there]
        lines = (Inked(light, "fine"), Inked(heavy, "heavy"))
        return Drawn(colours=colours, lines=lines, words=self._words(boxes, manner))

    def _words(self, boxes: list[Box], manner: Manner) -> list[Setting]:
        """Each name in its box, smaller where the box is short, or outside where it is too short."""
        full = manner.type_size(_NAME)
        words: list[Setting] = []
        taken = list(boxes)
        for name, box in zip(self.names, boxes, strict=True):
            if not name:
                continue
            size = min(full, _TALLEST * (box[3] - box[1]))
            word = Setting(name, size, anchor=(0.0, 0.0), align="middle", face=manner.faces.words)
            wide = measure_setting(word)[0]
            shrunk = min(1.0, (box[2] - box[0]) / (wide + 2 * _ROOM * size))
            if shrunk >= _LEAST:
                word = _set(word, size * shrunk, (box[0] + box[2]) / 2, (box[1] + box[3]) / 2)
            else:
                word = self._outside(replace(word, size=size * _LEAST), box, taken)
            taken.append(_box_of(word))
            words.append(word)
        return words

    def _outside(self, word: Setting, box: Box, taken: list[Box]) -> Setting:
        """A name beside its box, under it or over it: the first place where nothing stands."""
        wide, tall = measure_setting(word)
        across, down = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
        aside, away = wide / 2 + _AWAY * word.size, tall / 2 + _AWAY * word.size
        tries = [
            (box[2] + aside, down),
            (box[0] - aside, down),
            (across, box[3] + away),
            (across, box[1] - away),
        ]
        placed = [_set(word, word.size, *place) for place in tries]
        free = [each for each in placed if not any(_meet(_box_of(each), other) for other in taken)]
        return (free or placed[2:])[0]


def _set(word: Setting, size: float, x: float, y: float) -> Setting:
    """A word at a size with its middle at a place."""
    sized = replace(word, size=size)
    # By the height of a capital and not of its own tallest letter, so that names in a row are level.
    capital = measure_setting(replace(sized, text="H"))[1]
    return replace(sized, anchor=(x, y + capital / 2))


def _box_of(word: Setting) -> Box:
    """The box a word set from its middle takes up."""
    wide, tall = measure_setting(word)
    x, y = word.anchor or (0.0, 0.0)
    return x - wide / 2, y - tall, x + wide / 2, y + 0.2 * word.size


def _meet(one: Box, other: Box) -> bool:
    """Whether two boxes share any paper."""
    return one[0] < other[2] and other[0] < one[2] and one[1] < other[3] and other[1] < one[3]
