"""Lines that areas share, each held once: the coasts and borders of a map, and any outline made of them.

Key type: `SharedLines`, lines with what lies on either side of each. Key function: `joined`, lines put end to end.

An area here is a part, a number from 0 on: a country, or a piece of one such as Wales. The outline of some parts is the
lines that have one of them on one side only, so what is between them dissolves: Africa is one outline and not fifty.

Invariants: a line is longitudes and latitudes, straight in degrees from point to point, and never runs along a side
that the data has only because it was cut at 180 degrees or at a pole. An outline has its inside on the left. Two ends
at one place meet, whether they call it 180 or -180.
"""

from collections import defaultdict
from collections.abc import Collection, Sequence
from dataclasses import dataclass
from functools import cached_property

import numpy as np

from pyntpot.atlas.sphere import along_degrees, vectors

#: What lies on a side of a line where there is no part: the sea, or the edge of the data.
NOTHING = -1
#: The furthest apart that the points of a line are when it is bent, in degrees.
_STEP_DEG = 1.0
#: How finely two ends are told apart, in parts of the Earth's radius: some 60 metres.
_PARTS = 100_000

type _End = tuple[int, ...]


@dataclass(frozen=True, eq=False)
class SharedLines:
    """Lines, and the parts that lie on either side of each.

    Attributes:
        lines: Each line's longitudes and latitudes, `(n, 2)`. One that crosses 180 degrees goes on past it.
        sides: The part on the left and the part on the right of each, `(n, 2)`, -1 for the sea.
        disputed: Whether each is a border that is disputed.
        names: What each part is called.
    """

    lines: Sequence[np.ndarray]
    sides: np.ndarray
    disputed: np.ndarray
    names: tuple[str, ...]

    @cached_property
    def bent(self) -> tuple[np.ndarray, ...]:
        """Each line as vectors on the sphere, with points enough to follow its sides."""
        return tuple(vectors(along_degrees(line, _STEP_DEG)) for line in self.lines)

    def round(self, parts: Sequence[int]) -> list[np.ndarray]:
        """The outlines and holes of some parts taken as one, as rings of vectors with the inside on the left."""
        left, right = np.isin(self.sides, np.asarray(parts, int)).T
        pieces = [self.bent[n] for n in np.flatnonzero(left & ~right)]
        pieces += [self.bent[n][::-1] for n in np.flatnonzero(right & ~left)]
        return [ring[:-1] for ring in joined(pieces, closed=True)]


def joined(pieces: Sequence[np.ndarray], *, closed: bool = False) -> list[np.ndarray]:
    """Lines of vectors put end to end: each on to one that begins where it stops.

    Args:
        pieces: The lines. They are followed the way they run.
        closed: Whether the lines are the sides of areas. A line whose end meets no other is then taken to the nearest
            beginning that is left, as it is when the data stops at 180 degrees and has nothing beyond, and each comes
            back with its first point again at its end.
    """
    begins: dict[_End, list[int]] = defaultdict(list)
    for n, piece in enumerate(pieces):
        begins[_end(piece[0])].append(n)
    left = set(range(len(pieces)))
    ends = {_end(piece[-1]) for piece in pieces}
    # A line that nothing leads to goes first, so that no line is begun in its middle.
    order = sorted(range(len(pieces)), key=lambda n: (_end(pieces[n][0]) in ends, n))
    out = []
    for first in order:
        if first not in left:
            continue
        run, at = [pieces[first]], first
        left.discard(first)
        while (at := _next(begins[_end(run[-1][-1])], left)) >= 0:
            left.discard(at)
            run.append(pieces[at][1:])
        out.append(np.concatenate(run))
    return _closed(out) if closed else out


def _end(place: np.ndarray) -> _End:
    """A place as something that is the same for two ends that meet: on the sphere, so 180 is -180."""
    return tuple(int(v) for v in np.rint(place * _PARTS))


def _next(found: list[int], left: Collection[int]) -> int:
    """The first of some lines that is still left, or -1."""
    return next((n for n in found if n in left), -1)


def _closed(lines: Sequence[np.ndarray]) -> list[np.ndarray]:
    """Lines closed to rings, those whose ends are apart by way of the nearest beginning."""
    rings = [line for line in lines if _end(line[0]) == _end(line[-1])]
    open_ones = [line for line in lines if _end(line[0]) != _end(line[-1])]
    while open_ones:
        run = open_ones.pop(0)
        while open_ones:
            near = [float(np.linalg.norm(run[-1] - line[0])) for line in (run, *open_ones)]
            best = int(np.argmin(near))
            if best == 0:
                break
            run = np.concatenate([run, open_ones.pop(best - 1)])
        rings.append(np.concatenate([run, run[:1]]))
    return rings
