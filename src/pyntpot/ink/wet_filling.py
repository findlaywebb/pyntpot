"""The parts of one thing laid in one sheet of water, so that their colours run together.

Key names: `WetThing`, the wash of one thing, which its parts are added to and which then dries;
`wet_things`, one for every thing of a drawing that has a part laid wet; `thing_of`, which thing a part
is of.

It says neither how strong a colour is nor what lies in front: it is told both.

Invariants: water stays inside the parts as they are seen, so nothing is laid outside them or under what
is in front; a part of no strength is dry paper that the rest goes round.
"""

import math
from collections import defaultdict
from collections.abc import Hashable, Mapping, Sequence
from dataclasses import dataclass

import numpy as np

from pyntpot.ink.noise import F32
from pyntpot.ink.overlapping import taken
from pyntpot.ink.pigment_table import Pigment
from pyntpot.ink.recipe_geometry import PaintedPart
from pyntpot.ink.shapes import line_arrays
from pyntpot.ink.sheet import Sheet
from pyntpot.ink.wet_wash import WetWash
from pyntpot.ink.windowing import Window

#: How deep the water of a part is that is dropped into the others, where the first is a full wash.
_DROPPED = 0.4


@dataclass(frozen=True)
class _Drop:
    """One part as it is laid: where, how much of each pigment, and how long after the first."""

    cover: np.ndarray
    strengths: dict[str | Pigment, float | np.ndarray]
    wait: float


class WetThing:
    """One thing's wash. Its parts and what lies in front of them are told to it nearest first.

    Attributes:
        window: The part of the plate it is worked in.
    """

    def __init__(self, window: Window) -> None:
        """A thing none of whose parts has been added."""
        self.window = window
        rows, columns = window
        self._in_front = np.zeros((rows.stop - rows.start, columns.stop - columns.start), F32)
        self._drops: list[_Drop] = []

    def hide(self, whole: np.ndarray) -> None:
        """Keep every part added after this from under something.

        Args:
            whole: What lies in front, as large as the plate.
        """
        np.maximum(self._in_front, whole[self.window], out=self._in_front)

    def add(
        self, whole: np.ndarray, strengths: Mapping[str, np.ndarray], *, gap: float, wait: float
    ) -> None:
        """Add a part, which lies behind those already added.

        Args:
            whole: Its whole shape, as large as the plate.
            strengths: How strong each pigment is at each pixel of the window. With none, the part is
                kept dry.
            gap: How far short of what is in front it stops, in render pixels, as `taken` has it.
            wait: How long after the first part it is dropped in, in drying times.
        """
        if not strengths:
            self.hide(whole)
            return
        cover = np.clip(whole[self.window] - taken(self._in_front, gap), 0.0, 1.0)
        self._drops.append(_Drop(cover, {**strengths}, wait))

    def dried(self, sheet: Sheet, *, seed: int) -> dict[str, np.ndarray]:
        """Lay the parts from the back to the front, and let the whole dry.

        Args:
            sheet: The plate's sheet, which has a kind.
            seed: The seed of the wash.

        Returns:
            The density of each pigment in the window.

        Raises:
            ValueError: When the sheet has no `kind`.
        """
        if not self._drops:
            return {}
        covered = np.maximum.reduce([drop.cover for drop in self._drops])
        wash = WetWash(sheet._window(*self.window), masked=1 - covered, seed=seed)
        waited, water = 0.0, 1.0
        for number, drop in enumerate(reversed(self._drops)):
            if number and drop.wait > waited:
                wash.wait(drop.wait - waited)
                waited = drop.wait
            wash.fill(drop.cover, drop.strengths, water=water)
            water = _DROPPED
        return wash.dry_by_pigment()


def thing_of(part: PaintedPart) -> Hashable:
    """What tells the thing a part is of from the next: its innermost group, or itself."""
    return part.shape.groups[-1] if part.shape.groups else id(part)


def wet_things(
    parts: Sequence[PaintedPart], sheet: Sheet, *, room_px: float
) -> dict[Hashable, WetThing]:
    """A wash for each thing that has a part laid wet on the plate.

    Args:
        parts: The fills of a drawing, in the sheet's render pixels.
        sheet: The sheet they are for.
        room_px: How far round a thing its wash is worked, in full-size pixels.

    Returns:
        The washes by `thing_of`, with nothing in them. A thing that is wholly off the plate has none.
    """
    lines: defaultdict[Hashable, list[np.ndarray]] = defaultdict(list)
    for part in parts:
        if part.how.fill == "wet":
            lines[thing_of(part)] += line_arrays(part.shape)
    room, size = room_px * sheet.scale, (sheet.w, sheet.h)
    out = {}
    for thing, own in lines.items():
        points = np.concatenate(own)
        columns, rows = (
            slice(max(math.floor(least - room), 0), min(math.ceil(most + room), end))
            for least, most, end in zip(points.min(axis=0), points.max(axis=0), size, strict=True)
        )
        if rows.start < rows.stop and columns.start < columns.stop:
            out[thing] = WetThing((rows, columns))
    return out
