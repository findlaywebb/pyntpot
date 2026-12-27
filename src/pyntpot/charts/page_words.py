"""The words that belong to the page and not to a value: the title over a chart and the note under it.

Key functions: `set_over`, a title in the middle of the space over everything drawn; `note_rows`, a note in the space
under it, wrapped; `credit_rows`, a credit at the foot of the page.

Invariants: both are as large as the manner has them, or as much smaller as the space needs.
"""

from collections.abc import Iterator, Sequence
from dataclasses import replace

import numpy as np

from pyntpot.charts.drawn import Drawn
from pyntpot.charts.manner import Manner
from pyntpot.charts.word_parts import rows_extent, title_rows
from pyntpot.letters import Setting, measure_setting, paragraph

#: The most of the page's width a title and a note take up.
_WIDEST = 0.84
#: The most of the space over a chart that a title takes up, and of the space under it that a note does.
_FULLEST = 0.74
#: The paper kept clear at the page's edge, which a plate's mark goes round, as a share of its height.
_EDGE = 0.045
#: A note's size, in figures' sizes, and how far apart its rows are.
_NOTE, _LEADING = 1.3, 1.3
#: A credit's size, in figures' sizes.
_CREDIT = 0.8
#: The narrowest a sheet can be, in pixels, for words to go on it at all.
_SMALLEST = 0.2


def set_over(
    text: str, drawn: Sequence[Drawn], size: tuple[int, int], manner: Manner
) -> tuple[Setting, ...]:
    """A title's rows, in the middle of the space between the top of the page and the first thing drawn."""
    w, h = size
    top, foot = _EDGE * h, min(_levels(drawn), default=h / 2)
    wide, tall, deep = rows_extent(title_rows(text, (0.0, 0.0), manner))
    room = max(foot - top, 0.0)
    share = min(1.0, _WIDEST * w / wide, max(_FULLEST * room / (tall + deep), _SMALLEST))
    first = top + (room - share * (tall + deep)) / 2 + share * tall
    return title_rows(text, (w / 2, first), manner, share)


def note_rows(
    text: str,
    drawn: Sequence[Drawn],
    size: tuple[int, int],
    manner: Manner,
    credit: Sequence[Setting] = (),
) -> tuple[Setting, ...]:
    """A note's rows, in the middle of the space between the last thing drawn and what is at the foot of the page."""
    w, h = size
    top, foot = (
        max(_levels(drawn), default=h / 2),
        min(_levels([Drawn(words=credit)]), default=(1 - _EDGE) * h),
    )
    pattern = Setting(
        text, manner.type_size(_NOTE), anchor=(w / 2, 0.0), align="middle", face=manner.faces.words
    )
    rows = paragraph(pattern, _WIDEST * w, leading=_LEADING)
    tall = measure_setting(replace(pattern, text="H"))[1]
    deep = (len(rows) - 1) * _LEADING * pattern.size
    room = max(foot - top, 0.0)
    share = min(1.0, max(0.9 * room / (tall + deep + 0.3 * pattern.size), _SMALLEST))
    if share < 1:
        pattern = replace(pattern, size=share * pattern.size)
        rows, tall = paragraph(pattern, _WIDEST * w, leading=_LEADING), share * tall
        deep = (len(rows) - 1) * _LEADING * pattern.size
    down = top + (room - tall - deep) / 2 + tall
    return tuple(
        replace(row, anchor=(row.anchor[0], row.anchor[1] + down)) for row in rows if row.anchor
    )


def credit_rows(text: str, size: tuple[int, int], manner: Manner) -> tuple[Setting, ...]:
    """A credit's rows, small, the last of them at the foot of the page."""
    w, h = size
    small = manner.type_size(_CREDIT)
    pattern = Setting(text, small, anchor=(w / 2, 0.0), align="middle", face=manner.faces.words)
    rows = paragraph(pattern, _WIDEST * w, leading=_LEADING)
    foot = (1 - _EDGE) * h - 0.6 * small - (len(rows) - 1) * _LEADING * small
    return tuple(
        replace(row, anchor=(row.anchor[0], row.anchor[1] + foot)) for row in rows if row.anchor
    )


def _levels(drawn: Sequence[Drawn]) -> Iterator[float]:
    """How far down the page everything drawn begins and ends."""
    for part in drawn:
        lines = [line for each in (*part.colours,) for line in each.shapes]
        lines += [line for each in (*part.stripes, *part.lines) for line in each.lines]
        for line in lines:
            if len(line):
                level = np.asarray(line)[:, 1]
                yield float(level.min())
                yield float(level.max())
        for box in part.borders:
            yield box[1] - 4.0
            yield box[3] + 4.0
        for word in part.words:
            if word.anchor is not None:
                yield word.anchor[1] - 0.72 * word.size
                yield word.anchor[1] + 0.25 * word.size
