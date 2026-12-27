"""The random fields of many strokes at once, each from its own stroke's generator.

Key names: `Lengths`, how many samples each stroke has in arrays that are as long as the longest;
`Draws`, what a tip and its noises are made from; `draw_all`, which takes that from the strokes'
generators; `noise_along`, `pyntpot.ink.tip.fbm1` for all of them.

Strokes share an array by being padded: past its end a stroke repeats its own last sample, which
changes nothing that is worked out a sample at a time. A mean or a spread does depend on how many
samples there are, so `Lengths.reduced` takes those over each stroke's own.

It lays nothing. The order the generators are drawn in is `pyntpot.ink.stamping.stamp_along`'s.

Invariants: each generator gives the numbers it would give there, in the same order, and each field
is the same to the bit.
"""

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from functools import cached_property

import numpy as np

from pyntpot.ink.brush import Brush
from pyntpot.ink.noise import F32
from pyntpot.ink.stroke_path import pressure_cell, wander_cell
from pyntpot.ink.stroke_tip import CLUMPS, break_cell, drift_cell

#: The finest a lattice's cells get, and the least length it is laid over, in pixels.
_LEAST_CELL_PX, _LEAST_SPAN_PX = 1.5, 1.0
#: A lattice has this many more nodes than whole cells.
_NODES = 3
#: A field's spread is brought to a sine's, but a spread under the floor is not blown up.
_SINE, _FLOOR = 0.707, 0.30
_MOST = 1.6
#: The directions' phases in a break texture.
_PHASES = 3


@dataclass(frozen=True)
class Lengths:
    """How many samples each stroke has, in arrays padded to the longest.

    Attributes:
        counts: The samples of each stroke.
    """

    counts: np.ndarray

    @cached_property
    def alike(self) -> list[tuple[int, np.ndarray]]:
        """Each count, and which strokes have it."""
        return [(int(n), np.flatnonzero(self.counts == n)) for n in np.unique(self.counts)]

    @cached_property
    def inside(self) -> np.ndarray:
        """At or before each stroke's end, `(strokes, samples)`: the place of the sample to read."""
        return np.minimum(np.arange(self.counts.max()), self.counts[:, None] - 1)

    def stacked(self, lines: Sequence[np.ndarray], kind: type[np.floating]) -> np.ndarray:
        """Each stroke's own samples as a row, its last repeated past its end."""
        out = np.empty((len(lines), int(self.counts.max())), kind)
        for row, line in zip(out, lines, strict=True):
            row[: len(line)] = line
            row[len(line) :] = line[-1]
        return out

    def ended(self, field: np.ndarray) -> np.ndarray:
        """A field `(strokes, samples)` with each stroke's last sample repeated past its end."""
        return np.take_along_axis(field, self.inside, axis=1)

    def reduced(self, how: Callable[..., np.ndarray], field: np.ndarray) -> np.ndarray:
        """`how`, such as `np.mean`, over each stroke's own samples of a field."""
        out = np.empty(len(field), field.dtype)
        for count, which in self.alike:
            out[which] = how(field[which, :count].reshape(len(which), -1), axis=1)
        return out


@dataclass(frozen=True)
class Draws:
    """The numbers some strokes' generators gave.

    Attributes:
        tips: Those that make the tip, `(strokes, draws)`, as `draw_tip` takes them; the clumps'
            spacing is `slant`.
        slant: How far apart each tip's clumps are, a stroke a row.
        press: The pressure's lattice nodes, `(octaves, strokes, nodes, 1)`.
        wander: The wander's.
        drift: The bristles' drift's, `(octaves, strokes, nodes, bristles)`.
        breaks: Their breaks'.
    """

    tips: np.ndarray
    slant: np.ndarray
    press: list[np.ndarray]
    wander: list[np.ndarray]
    drift: list[np.ndarray]
    breaks: list[np.ndarray]


def draw_all(rngs: Sequence[np.random.Generator], t: np.ndarray, bristles: int, b: Brush) -> Draws:
    """Draw every number that some strokes of an organic brush are made from.

    Args:
        rngs: Each stroke's generator.
        t: Arc length along each stroke, `(strokes, samples)`, its last repeated past its end.
        bristles: How many bristles the tip has.
        b: The brush.
    """
    spans = np.maximum((t[:, -1] - t[:, 0]).astype(np.float64), _LEAST_SPAN_PX)
    cells = [f(b) for f in (pressure_cell, wander_cell, drift_cell, break_cell)]
    counts = [
        np.array([(spans / c).astype(np.int64) + _NODES for c in _cells(cell, b)]) for cell in cells
    ]
    rows = (1, 1, bristles, bristles)
    # A phase that only a sine brush reads, two lattices, and the first of the tip.
    lines = 1 + counts[0].sum(0) + counts[1].sum(0)
    after = (2 + b.starve) * bristles + _PHASES * b.dir_dry
    lasts = after + (counts[2].sum(0) + counts[3].sum(0)) * bristles
    sizes = lines + 2 * bristles + 1 + lasts
    starts = np.cumsum(sizes) - sizes
    plain, slant = np.empty(int(sizes.sum())), np.empty((len(rngs), 1))
    for n, (rng, start, line, last) in enumerate(
        zip(rngs, starts.tolist(), lines.tolist(), lasts.tolist(), strict=True)
    ):
        clumped = start + line + bristles + 1
        weighed = clumped + bristles
        rng.random(out=plain[start:clumped])
        slant[n] = rng.uniform(*CLUMPS)
        rng.random(out=plain[clumped:weighed])
        # The phases of a sine drift, which a lattice brush draws and does not read.
        rng.normal(size=2 * bristles)
        rng.random(out=plain[weighed : weighed + last])
    lattice = plain.astype(F32) * F32(2.0) - F32(1.0)
    tip_from = starts + lines
    tips = plain[tip_from[:, None] + np.arange(2 * bristles + 1 + after)]
    at = [starts + 1, starts + 1 + counts[0].sum(0), tip_from + tips.shape[1]]
    at.append(at[2] + counts[2].sum(0) * bristles)
    fields = [_blocks(lattice, *each) for each in zip(at, counts, rows, strict=True)]
    return Draws(tips, slant, *fields)


def noise_along(
    t: np.ndarray, cell: float, b: Brush, lattice: list[np.ndarray], lengths: Lengths
) -> np.ndarray:
    """`pyntpot.ink.tip.fbm1` for many strokes.

    Source: `value-noise` in docs/explanation/references.md.
    Source: `fbm` in docs/explanation/references.md.

    Args:
        t: Arc length along each stroke, `(strokes, samples)`.
        cell: The coarsest lattice spacing.
        b: The brush, for the octaves.
        lattice: Each octave's nodes, `(strokes, nodes, fields)`.
        lengths: How many of the samples are each stroke's own.

    Returns:
        The fields, `(strokes, samples, fields)`.
    """
    rows = lattice[0].shape[2]
    out = np.zeros((*t.shape, rows), F32)
    amp, total = 1.0, 0.0
    along = t - t[:, :1]
    for size, nodes in zip(_cells(cell, b), lattice, strict=True):
        u = along / size
        i0 = np.minimum(np.floor(u).astype(np.int32), nodes.shape[1] - 2)
        f = (u - i0).astype(F32)
        f = (f * f * (3 - 2 * f))[..., None]
        at = i0 + np.arange(len(t))[:, None] * nodes.shape[1]
        flat = nodes.reshape(-1, rows)
        low = flat.take(at, axis=0)
        out += F32(amp) * (low + (flat.take(at + 1, axis=0) - low) * f)
        total += amp
        amp *= 0.5
    out /= F32(max(total, 1e-6))
    spreads = lengths.reduced(np.std, out).astype(np.float64)
    scale = (_SINE / np.maximum(spreads, _FLOOR)).astype(F32)
    return np.clip(out * scale[:, None, None], -_MOST, _MOST)


def _blocks(lattice: np.ndarray, at: np.ndarray, counts: np.ndarray, rows: int) -> list[np.ndarray]:
    """Each octave's nodes out of the flat draws, `(strokes, nodes, rows)`, padded to the most nodes."""
    out = []
    for count in counts:
        node = at[:, None, None] + np.arange(count.max())[:, None] * rows + np.arange(rows)
        out.append(lattice[np.minimum(node, len(lattice) - 1)])
        at = at + count * rows
    return out


def _cells(cell: float, b: Brush) -> list[float]:
    """The spacing of each octave's lattice."""
    return [max(cell / (b.org_lac**octave), _LEAST_CELL_PX) for octave in range(b.org_oct)]
