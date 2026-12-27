"""Where the shapes of a drawing meet, so that a border two of them share is redrawn once.

Key functions: `cut_at_meetings`, a set of lines as the stretches they are made of, each held once;
`Cut.joined`, the lines again from the stretches redrawn.

The cells of a mosaic, or the counties of a map, share their borders point for point. Redrawn each by
itself, every border would come out twice, with paper or a dark seam between. Two lines share a
stretch when they have the same points along it, to a hundredth of a pixel; a line that only runs
close to another, or passes a corner of it between two points, shares nothing.

It redraws nothing itself.

Invariants: every line comes back whole from its own stretches; a stretch runs the same way and begins
at the same point whichever line it was met in first.
"""

import itertools
from collections import defaultdict
from collections.abc import Callable, Sequence
from dataclasses import dataclass

import numpy as np

#: Two points are one when they are the same to this many parts of a pixel.
_PER_PIXEL = 100
#: A point inside a line, or on a border two shapes share, has this many neighbours at most.
_PASSED = 2

_Key = tuple[int, int]


@dataclass(frozen=True)
class Cut:
    """A set of lines as the stretches they are made of.

    Attributes:
        stretches: Each stretch once, `(n, 2)`. An island's whole ring is one.
        parts: For each line, its stretches in order: which, and whether the line runs it backwards.
    """

    stretches: list[np.ndarray]
    parts: list[list[tuple[int, bool]]]

    def joined(self, line: int, redrawn: Sequence[np.ndarray]) -> np.ndarray:
        """One line put together again from its stretches as they were redrawn.

        Args:
            line: Which line.
            redrawn: A line for each of `stretches`, meeting where they met.

        Returns:
            The line.
        """
        runs = [redrawn[i][::-1] if back else redrawn[i] for i, back in self.parts[line]]
        return np.concatenate([runs[0], *(run[1:] for run in runs[1:])])

    def first_met(self) -> list[list[np.ndarray]]:
        """For each line, the stretches no line before it has, the way the line runs them."""
        return [
            [self.stretches[i][::-1] if back else self.stretches[i] for i, back in new]
            for new in self._first_runs()
        ]

    def each_first_met(self, change: Callable[[np.ndarray], np.ndarray]) -> list[np.ndarray]:
        """Each of `stretches` changed as the line that has it first runs it, for `joined`."""
        out = dict(enumerate(self.stretches))
        for i, back in itertools.chain.from_iterable(self._first_runs()):
            out[i] = change(out[i][::-1])[::-1] if back else change(out[i])
        return list(out.values())

    def _first_runs(self) -> list[list[tuple[int, bool]]]:
        """For each line, those of its `parts` that no line before it has."""
        met: set[int] = set()
        out: list[list[tuple[int, bool]]] = []
        for part in self.parts:
            out.append([(i, back) for i, back in part if i not in met])
            met |= {i for i, _ in part}
        return out


def cut_at_meetings(lines: Sequence[np.ndarray]) -> Cut:
    """Cut lines where more than two ways meet, and at the ends of the open ones.

    Args:
        lines: The lines, each `(n, 2)`; one that ends on its first point is closed.

    Returns:
        Their stretches.
    """
    named = [_keys(line) for line in lines]
    ends = _meetings(named)
    found: dict[tuple[_Key, ...], int] = {}
    stretches: list[np.ndarray] = []
    parts: list[list[tuple[int, bool]]] = []
    for line, whole in zip(lines, named, strict=True):
        points, keys = _begun_alike(line, whole, ends)
        cuts = [i for i, key in enumerate(keys) if key in ends or i in {0, len(keys) - 1}]
        part: list[tuple[int, bool]] = []
        for a, b in itertools.pairwise(cuts):
            run = tuple(keys[a : b + 1])
            back = run[::-1] < run
            name = run[::-1] if back else run
            if name not in found:
                found[name] = len(stretches)
                stretches.append(points[a : b + 1][::-1] if back else points[a : b + 1])
            part.append((found[name], back))
        parts.append(part)
    return Cut(stretches, parts)


def _keys(line: np.ndarray) -> list[_Key]:
    """Each point as the whole hundredths it is told apart by."""
    return [(x, y) for x, y in np.rint(line * _PER_PIXEL).astype(np.int64).tolist()]


def _meetings(lines: Sequence[list[_Key]]) -> set[_Key]:
    """The points where a line has to be cut."""
    beside: defaultdict[_Key, set[_Key]] = defaultdict(set)
    ends: set[_Key] = set()
    for keys in lines:
        if keys[0] != keys[-1]:
            ends |= {keys[0], keys[-1]}
        for a, b in itertools.pairwise(keys):
            if a != b:
                beside[a].add(b)
                beside[b].add(a)
    return ends | {key for key, near in beside.items() if len(near) > _PASSED}


def _begun_alike(
    line: np.ndarray, keys: list[_Key], ends: set[_Key]
) -> tuple[np.ndarray, list[_Key]]:
    """A line, or a ring turned to begin where it is cut: at a meeting, or at its lowest point."""
    if keys[0] != keys[-1] or len(keys) < _PASSED + 1:
        return line, keys
    first = next((i for i, key in enumerate(keys) if key in ends), keys.index(min(keys)))
    turned = np.concatenate([line[first:-1], line[: first + 1]])
    return turned, keys[first:-1] + keys[: first + 1]
