"""Many strokes stamped, the short ones together.

Key function: `stamp_many`, which is `pyntpot.ink.stamping.stamp` in a loop, to the bit. Most of a short
stroke's time goes in calls and not in arithmetic, so here strokes of about the same length go
through each step as one array.

The steps are the stamp's own (`pyntpot.ink.stroke_path`, `pyntpot.ink.stroke_tip`, `pyntpot.ink.deposit`),
which take an axis of strokes before their own. Four are written again for many: the resampling and the
corner smoothing here, the lattice noise in `pyntpot.ink.batch_fields` and a blot's cover in
`pyntpot.ink.batch_deposit`. A property test holds all of it to the stamp.

It does not stamp a stroke whose density or pigments change along it. A brush that is not `organic`,
or that holds its ends, is stamped one stroke at a time.

Invariants: the accumulators end as the loop leaves them, bit for bit; strokes are laid in the order given.
"""

from collections.abc import Iterable, Sequence
from dataclasses import dataclass, fields, replace

import numpy as np

from pyntpot.ink.batch_deposit import Laid, blots, lay_in_order, split_corners
from pyntpot.ink.batch_fields import Draws, Lengths, draw_all, noise_along
from pyntpot.ink.brush import Brush
from pyntpot.ink.deposit import channels, weights
from pyntpot.ink.noise import F32
from pyntpot.ink.stamping import stamp
from pyntpot.ink.stroke import Lay, Sampled, StrokeProfile, Tip, Trace
from pyntpot.ink.stroke_path import (
    TAU,
    ended,
    enters,
    normals,
    pressure_cell,
    resampled,
    wander_cell,
    wandered,
    width_times,
    worn,
)
from pyntpot.ink.stroke_tip import (
    break_cell,
    bristle_loads,
    bristle_weights,
    cored,
    drift_cell,
    lanes,
    offsets,
    samples_across,
    shared_drift,
)
from pyntpot.ink.tip import smoothing_reach

#: One stroke: its path in render pixels, its generator, and a width multiplier along it or None.
type Stroke = tuple[np.ndarray, np.random.Generator, np.ndarray | None]

#: About how many samples are held before they are laid: enough to find strokes of like length.
_WINDOW = 1 << 18
#: Strokes share an array when the longest is at most this many times the shortest.
_ALIKE = 1.3
#: The accumulators beside the ink's, in the order their weights are worked out.
_CHANNELS = ("res", "tooth")
#: Stands for what only a sine brush reads.
_NONE = np.empty(0, F32)


@dataclass(frozen=True)
class _Waiting:
    """One stroke, resampled, that is waiting for others."""

    order: int
    t: np.ndarray
    x: np.ndarray
    y: np.ndarray
    total: float
    down: bool
    rng: np.random.Generator
    times: np.ndarray | None


def stamp_many(
    acc: np.ndarray, strokes: Iterable[Stroke], b: Brush, aux: dict[str, np.ndarray] | None = None
) -> None:
    """Stamp strokes into an ink accumulator, one after another.

    Source: `bristle-brush` in docs/explanation/references.md.

    Args:
        acc: The accumulator, added to in place.
        strokes: The strokes, in the order they are laid. Each path, generator and width profile is as
            `pyntpot.ink.stamping.stamp` takes it, and no two strokes share a generator.
        b: The brush.
        aux: The accumulators from `ink_aux`, for a brush with one pigment.
    """
    if not (b.organic and not b.hold_ends and _plain(acc, aux)):
        for points, rng, widths in strokes:
            stamp(acc, points, b, rng, aux, widths)
        return
    waiting: list[_Waiting] = []
    held, tip = 0, samples_across(max(b.bristles, 2), b.width, b)
    for points, rng, widths in strokes:
        path = resampled(points, b)
        if path is None:
            continue
        times = width_times(path[0], path[3], widths)
        down = not enters(points, acc.shape, b)
        waiting.append(_Waiting(len(waiting), *path, down, rng, times))
        held += len(path[0]) * tip
        if held >= _WINDOW:
            _lay(acc, waiting, b, aux)
            waiting.clear()
            held = 0
    if waiting:
        _lay(acc, waiting, b, aux)


def _lay(
    acc: np.ndarray, waiting: list[_Waiting], b: Brush, aux: dict[str, np.ndarray] | None
) -> None:
    """Work out the strokes that are waiting, a group of like length at a time, and lay them in order."""
    laid = [part for group in _grouped(waiting) for part in _worked_out(group, b, aux, acc.shape)]
    kept = {} if aux is None else aux
    lay_in_order([acc, *(kept[key] for key in _CHANNELS if key in kept)], laid)


def _grouped(waiting: list[_Waiting]) -> list[list[_Waiting]]:
    """The strokes in groups of about the same length, all with a width profile or none with one."""
    groups: list[list[_Waiting]] = []
    for each in sorted(waiting, key=lambda s: (s.times is not None, len(s.t))):
        room = groups[-1][0] if groups else None
        if (
            room is None
            or (room.times is None) != (each.times is None)
            or len(each.t) > _ALIKE * len(room.t)
        ):
            groups.append([])
        groups[-1].append(each)
    return groups


def _plain(acc: np.ndarray, aux: dict[str, np.ndarray] | None) -> bool:
    """Whether the accumulators can be read as flat arrays, and hold no mix of pigments."""
    kept = {} if aux is None else aux
    flat = all(
        each.flags.c_contiguous and each.shape == acc.shape for each in (acc, *kept.values())
    )
    return flat and set(kept) <= set(_CHANNELS)


def _worked_out(
    group: Sequence[_Waiting], b: Brush, aux: dict[str, np.ndarray] | None, shape: tuple[int, ...]
) -> list[Laid]:
    """The ink of strokes of about the same length, those whose tips are sampled alike together."""
    lengths = Lengths(np.array([len(each.t) for each in group]))
    t, x, y = (
        lengths.stacked([getattr(each, name) for each in group], F32) for name in ("t", "x", "y")
    )
    tr = _traced(t, x, y, np.array([each.total for each in group]), b, lengths)
    m = max(b.bristles, 2)
    draws = draw_all([each.rng for each in group], t, m, b)
    down = np.array([each.down for each in group])
    press = 1.0 + b.press * noise_along(t, pressure_cell(b), b, draws.press, lengths)[..., 0]
    press = ended(press, tr, b, np.where(down, F32(b.load), F32(0.0))[:, None])
    times = [each.times for each in group if each.times is not None]
    ink = worn(press, b, lengths.stacked(times, np.float64) if times else None)
    tr = wandered(tr, b.wobble * noise_along(t, wander_cell(b), b, draws.wander, lengths)[..., 0])
    tip = _tip(t, m, b, draws, lengths)
    mean_w = lengths.reduced(np.mean, ink.width).astype(np.float64)
    across = np.array([samples_across(m, each, b) for each in mean_w.tolist()])
    laid = []
    for m_hi in np.unique(across).tolist():
        which = np.flatnonzero(across == m_hi)
        some = _some(tip, which)
        lay = _laid_out(_some(tr, which), _some(ink, which), some, (m_hi, mean_w[which]), b)
        order = np.array([group[n].order for n in which.tolist()])
        part = Lengths(lengths.counts[which])
        laid.append(_inked(lay, (order, part, down[which]), b, aux, (shape[0], shape[1])))
    return laid


def _traced(
    t: np.ndarray, x: np.ndarray, y: np.ndarray, totals: np.ndarray, b: Brush, lengths: Lengths
) -> Trace:
    """`pyntpot.ink.stroke_path.traced` for many strokes, once they are resampled."""
    if b.smooth > 0:
        reach = np.array(
            [
                smoothing_reach(count, b.smooth, total / max(count - 1, 1))
                for count, total in zip(lengths.counts.tolist(), totals.tolist(), strict=True)
            ]
        )
        x, y = _smoothed(x, reach, lengths), _smoothed(y, reach, lengths)
    nx, ny = normals(x, y)
    # The last sample has no next one: its normal is that of the two before it.
    rows, last = np.arange(len(x))[:, None], lengths.counts[:, None] - 1
    ends = rows, last + np.array([-1, 0])
    for side, end in zip((nx, ny), normals(x[ends], y[ends]), strict=True):
        side[rows, last] = end[:, 1:]
    return Trace(x, y, lengths.ended(nx), lengths.ended(ny), t, totals)


def _smoothed(line: np.ndarray, reach: np.ndarray, lengths: Lengths) -> np.ndarray:
    """One coordinate through `pyntpot.ink.tip.smooth_path`, `reach` samples each way."""
    k, longest = line.shape
    box = 2 * reach + 1
    taken = np.arange(longest + 2 * reach.max()) - reach[:, None]
    taken = np.clip(taken, 0, lengths.counts[:, None] - 1)
    sums = np.zeros((k, taken.shape[1] + 1), F32)
    upto = np.arange(longest) + box[:, None]
    # Past the end of a shorter stroke there is nothing to read; what is found there is not kept.
    upto = np.minimum(upto, taken.shape[1])
    for _ in range(2):
        np.cumsum(np.take_along_axis(line, taken, axis=1), axis=1, out=sums[:, 1:])
        line = (np.take_along_axis(sums, upto, axis=1) - sums[:, :longest]) / box[:, None].astype(
            F32
        )
        line = lengths.ended(line)
    return line


def _tip(t: np.ndarray, m: int, b: Brush, draws: Draws, lengths: Lengths) -> Tip:
    """`pyntpot.ink.stroke_tip.draw_tip` for many strokes, from what their generators gave."""
    u_log = np.linspace(-1.0, 1.0, m)
    gaps, turn, weighs, _, _, *more = np.split(
        draws.tips, np.cumsum([m, 1, m, m, m] + [m] * b.starve), axis=1
    )
    bw_log = bristle_weights(u_log, (gaps, weighs), (turn, draws.slant), b)
    res_log = bristle_loads(more[0], bw_log) if b.starve else None
    dir_ph = more[-1] * TAU if b.dir_dry else None
    jit_log = noise_along(t, drift_cell(b), b, draws.drift, lengths)
    if b.coherence > 0:
        jit_log = shared_drift(jit_log, b, lengths.reduced)
    along_log = noise_along(t, break_cell(b), b, draws.breaks, lengths)
    return Tip(m, u_log, bw_log, _NONE, _NONE, _NONE, res_log, dir_ph, jit_log, along_log)


def _laid_out(
    tr: Trace, ink: StrokeProfile, tip: Tip, across: tuple[int, np.ndarray], b: Brush
) -> Lay:
    """The strokes' tips sampled across, and where each sample is."""
    m_hi, mean_w = across
    u = np.linspace(-1.0, 1.0, m_hi).astype(F32)
    bw = np.array([np.interp(u, tip.u_log, each) for each in tip.bw_log]).astype(F32)
    res0 = None
    if tip.res_log is not None:
        res0 = np.array([np.interp(u, tip.u_log, each) for each in tip.res_log]).astype(F32)
    prof, bw = cored(u, bw, b)
    smp = Sampled(m_hi, u, bw, _NONE, _NONE, _NONE, _NONE, res0, prof, mean_w)
    return Lay(tr, ink, tip, smp, offsets(tr, ink, tip, smp, b))


def _inked(
    lay: Lay,
    who: tuple[np.ndarray, Lengths, np.ndarray],
    b: Brush,
    aux: dict[str, np.ndarray] | None,
    shape: tuple[int, int],
) -> Laid:
    """What the strokes lay, with the blot of each that is set down on the paper."""
    order, lengths, down = who
    wgt, wgt_r, wgt_t = channels(lay, weights(lay, lanes(lay.tr, lay.tip, lay.smp, b), b), aux, b)
    tr = lay.tr
    pos = (
        tr.x[..., None] + tr.nx[..., None] * lay.off,
        tr.y[..., None] + tr.ny[..., None] * lay.off,
    )
    at, inks = split_corners(pos, [each for each in (wgt, wgt_r, wgt_t) if each is not None], shape)
    blotted = blots(lay, pos, wgt > 0, down, (b, lengths, shape)) if b.pool > 0 else None
    return Laid(order, lengths.counts, at, inks, blotted)


def _some[R: (Trace, StrokeProfile, Tip)](record: R, which: np.ndarray) -> R:
    """The record of some of its strokes."""
    own = {f.name: getattr(record, f.name) for f in fields(record) if f.name != "u_log"}
    some = {
        name: each[which]
        for name, each in own.items()
        if isinstance(each, np.ndarray) and each.size
    }
    return replace(record, **some)
