"""The key to a map shaded in steps, or to its tints of height.

Key type: `StepsKey`.

It works in full-size pixels and draws nothing.

Invariants: a sample is laid with the colour and the strength of its own step; there is one for every step, though no country be in it;
and where a country has no number there is a hatched one that says so.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from itertools import pairwise

import numpy as np

from pyntpot.atlas.hatching import hatched
from pyntpot.atlas.shaded_part import Shaded
from pyntpot.atlas.tints_part import Tints
from pyntpot.charts import Coloured, Drawn, Inked, Manner
from pyntpot.charts.measures import figure_text
from pyntpot.ink import Point
from pyntpot.letters import Setting, measure_setting

#: How wide and how tall a sample is, how far apart two are, and the paper before its words, in figures' sizes.
_WIDE, _TALL, _APART, _AWAY = 2.6, 1.35, 0.42, 0.6
#: The title's size, and the paper under it, in figures' sizes.
_TITLE, _UNDER = 1.2, 0.75
#: How far a letter's feet are from the middle of its height, in type sizes.
_FEET = 0.33


@dataclass(frozen=True, eq=False)
class StepsKey:
    """A sample of each step of a shaded map, one under another, the lowest first, and what it stands for.

    A map's lines and its edge stop where it stands. Put it over the sea or past the edge of the map: the colour of a country goes on
    under it.

    Attributes:
        shaded: The shaded countries, or the tints. The samples have their colours, named or from the manner's pots.
        title: What the numbers are, such as "People to a square kilometre"; a line break begins a new row.
        at: Its top left corner, in full-size pixels.
        words: What is lettered beside each step, in place of "under 10", "10 to 50" and "50 and over".
        missing: What is lettered beside the hatched sample, which is there when a country on the map has no number.

    Raises:
        ValueError: When there are words, and not one for each step.
    """

    shaded: Shaded | Tints
    title: str
    at: Point
    words: Sequence[str] = ()
    missing: str = "no figures"

    def __post_init__(self) -> None:
        """Refuse words that leave a step without any."""
        count = len(self.shaded.steps) + 1
        if len(self.words) not in {0, count}:
            raise ValueError(f"StepsKey: there are {count} steps, and words for {len(self.words)}")

    @property
    def pots_of(self) -> Shaded | Tints:
        """The part whose pots it is drawn with."""
        return self.shaded

    def _told(self) -> list[str]:
        """What each step stands for."""
        if len(self.words):
            return list(self.words)
        steps = [figure_text(float(step)) for step in self.shaded.steps]
        between = [f"{low} to {high}" for low, high in pairwise(steps)]
        return [f"under {steps[0]}", *between, f"{steps[-1]} and over"]

    def drawn(self, manner: Manner) -> Drawn:
        """The title, the samples and their words."""
        size, (left, y) = manner.type_size(), self.at
        words: list[Setting] = []
        for row in self.title.split("\n") if self.title else []:
            y += _TITLE * size
            words.append(Setting(row, _TITLE * size, anchor=(left, y), face=manner.faces.words))
        y += _UNDER * size if self.title else 0.0
        colours: list[Coloured] = []
        lines: list[Inked] = []
        told = self._told()
        tones = [*self.shaded.tones(manner), None]
        if len(self.shaded.missing):
            told.append(self.missing)
        for text, tone in zip(told, tones, strict=False):
            right, foot = left + _WIDE * size, y + _TALL * size
            box = np.array([(left, y), (right, y), (right, foot), (left, foot)])
            if tone is None:
                lines.append(hatched([box], gives_way=False))
            else:
                colours.append(Coloured([box], tone[0], strength=tone[1], even=True))
            lines.append(Inked([np.concatenate([box, box[:1]])], "hair"))
            level = (y + foot) / 2 + _FEET * size
            anchor = (right + _AWAY * size, level)
            words.append(Setting(text, size, anchor=anchor, face=manner.faces.words))
            y = foot + _APART * size
        # A title begins at the left of the key, and the other words past their samples.
        begins = [left if word.size > size else left + (_WIDE + _AWAY) * size for word in words]
        ends = [x + measure_setting(word)[0] for x, word in zip(begins, words, strict=True)]
        right = max(left + _WIDE * size, *ends)
        ground = np.array([(left, self.at[1]), (right, self.at[1]), (right, y), (left, y)])
        return Drawn(colours=colours, lines=lines, words=words, clear=[ground])
