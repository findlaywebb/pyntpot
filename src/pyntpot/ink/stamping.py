"""The stamp: one stroke's bristles laid into an ink accumulator.

Key names: `stamp`, and `stamp_along` for a stroke whose density or pigments change along it.
A stamp walks a path in render pixels, draws a tip of logical bristles from
the generator, and deposits every bristle's ink bilinearly into the accumulator. Each stage of a
stroke is a step of its own: the path, the pressure and the width along it and its wander are
`pyntpot.ink.stroke_path`; the tip, where each bristle lands and what each carries are
`pyntpot.ink.stroke_tip`; what the weights are and how they are deposited is
`pyntpot.ink.deposit`; a density or a pigment mix that changes along the stroke is
`pyntpot.ink.profiles`.

It does not turn an accumulator into density (`pyntpot.ink.pad`), builds no brush
(`pyntpot.ink.brush`), and stamps one stroke at a time (`pyntpot.ink.stamping_batch`).

Invariants: the generator is drawn from in a fixed order (phase, pressure lattice, wander
lattice, the tip; the lattices only for an organic brush), so one seed gives one stroke; a
path shorter than 2.5 pixels stamps nothing; a path that starts on or beyond the
accumulator's edge (`enters`) is not set down: it carries no set-down load and no blot.
"""

from dataclasses import replace

import numpy as np

from pyntpot.ink.brush import Brush
from pyntpot.ink.deposit import channels, deposit, pool, weights
from pyntpot.ink.profiles import Along, at_stamps, density_profile, lay_mix, mix_profile
from pyntpot.ink.stroke import Lay
from pyntpot.ink.stroke_path import TAU, enters, pressure, traced, width_along, wobble
from pyntpot.ink.stroke_tip import draw_tip, lanes, offsets, sample_tip


def stamp(
    acc: np.ndarray,
    pts: np.ndarray,
    b: Brush,
    rng: np.random.Generator,
    aux: dict[str, np.ndarray] | None = None,
    wprof: np.ndarray | None = None,
) -> None:
    """Stamp one stroke's bristles into an ink accumulator.

    Source: `bristle-brush` in docs/explanation/references.md.

    Args:
        acc: The accumulator, added to in place.
        pts: The path in render pixels. Its points may be any distance apart: the
            path is resampled evenly along its length before it is stamped.
        b: The brush.
        rng: The generator the bristle pattern is drawn from.
        aux: The accumulators from `ink_aux`, added to in place alongside the
            ink. None when neither reservoir nor directional break is on.
        wprof: A width multiplier along the stroke, sampled evenly from its
            start to its end and interpolated onto the stamps. This is what a
            broad nib is: the mark thickens and thins with the angle between
            the stroke and the nib, and there is no other way to say so,
            because pressure is generated inside here and width follows it.
    """
    stamp_along(acc, pts, b, rng, Along(width=wprof), aux)


def stamp_along(
    acc: np.ndarray,
    pts: np.ndarray,
    b: Brush,
    rng: np.random.Generator,
    along: Along,
    aux: dict[str, np.ndarray] | None = None,
) -> None:
    """Stamp one stroke whose width, density or pigments change along its length.

    It is `stamp` in every other way: one tip, drawn once, for the whole stroke. The
    profiles draw nothing from the generator, so the same seed gives the same bristles
    with and without them.

    Source: `bristle-brush` in docs/explanation/references.md.

    Args:
        acc: The accumulator, added to in place.
        pts: The path in render pixels, as `stamp` takes it.
        b: The brush.
        rng: The generator the bristle pattern is drawn from.
        along: What changes along the stroke. One with nothing set is a plain `stamp`.
        aux: The accumulators from `ink_aux`, added to in place alongside the ink. A
            mix needs one opened with its number of `pigments`; a stroke with no mix
            laid into such an `aux` is all the first pigment.

    Raises:
        ValueError: When the density or the mix is empty, of the wrong rank, negative or
            not finite, when a sample of the mix has no pigment in it, or when the mix and
            `aux` disagree on the number of pigments. Nothing has been laid or drawn.
    """
    dens, mix = density_profile(along.density), mix_profile(along.mix, aux)
    tr = traced(pts, b)
    if tr is None:
        return
    if enters(pts, acc.shape, b):
        b = replace(b, load=0.0, pool=0.0)
    ph = float(rng.random()) * TAU
    ink = width_along(tr, b, pressure(tr, b, ph, rng), along.width)
    tr = wobble(tr, b, ph, rng)
    tip = draw_tip(tr.t, b, rng)
    smp = sample_tip(tip, b, ink.width)
    lay = Lay(tr, ink, tip, smp, offsets(tr, ink, tip, smp, b))
    laid = weights(lay, lanes(tr, tip, smp, b), b)
    if dens is not None:
        # Before the channels, so the reservoir and the break keep their ratio to the ink.
        laid = laid * at_stamps(dens, tr)[:, None]
        b = replace(b, pool=b.pool * float(dens[0]))
    wgt, wgt_r, wgt_t = channels(lay, laid, aux, b)
    px = tr.x[:, None] + tr.nx[:, None] * lay.off
    py = tr.y[:, None] + tr.ny[:, None] * lay.off
    deposit(acc, aux, (px, py), wgt, wgt_r, wgt_t)
    if b.pool > 0:
        pool(acc, b, lay, (px, py), wgt)
    if aux is not None and mix is not None:
        lay_mix(aux, mix, b, lay, (px, py), wgt)
