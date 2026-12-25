"""The profiles along a stroke: how dense its ink is, and which pigments it is mixed from.

Key names: `Along`, what changes along one stroke, as `stamp_along` takes it;
`density_profile` and `mix_profile`, which check it; `at_stamps`, a profile read at every stamp; `lay_mix`, each pigment's share of a stroke's ink laid
into its own accumulator; `pigment_densities`, one density split among those pigments.

A profile is sampled evenly from a stroke's start to its end. The width's own is read in
`pyntpot.ink.stamping`. Nothing here draws a random number or
chooses a colour: a pigment is a number, its place in the mix.

Invariants: a mix's shares sum to one at every stamp, so the pigments' accumulators hold the
stroke's ink between them; the densities `pigment_densities` gives sum to the one it split.
"""

from dataclasses import dataclass, replace

import numpy as np

from pyntpot.ink.brush import Brush, pigment_keys
from pyntpot.ink.deposit import deposit, pool
from pyntpot.ink.noise import F32, blur
from pyntpot.ink.stroke import Lay, Trace

#: The least ink, in an accumulator's units, that a pixel's mix is read from.
_MIN_INK = 1e-6
#: The rank of a mix profile: samples along the stroke, by pigments.
_MIX_RANK = 2


@dataclass(frozen=True, kw_only=True, eq=False)
class Along:
    """What changes along one stroke: its width, its density and the pigments it is mixed from.

    Each is a profile, sampled evenly from the stroke's start to its end and interpolated onto
    the stamps, and each is inert when it is not given.

    Attributes:
        width: A multiplier on the mark's width, as `stamp`'s `wprof` is. It takes two values
            or more; a single one is not read.
        density: A multiplier on the ink each stamp adds, the set-down blot included, so 0 lays
            nothing; one value holds the whole way. The ink then saturates, so half the ink is
            more than half the density where the brush is loaded.
        mix: The shares of each pigment, `(samples, pigments)`: each row is one sample's, and is
            scaled to sum to one. It needs an `aux` opened with as many `pigments`, and
            `pigment_densities` reads it back. It changes no other accumulator.
    """

    width: np.ndarray | None = None
    density: np.ndarray | None = None
    mix: np.ndarray | None = None


def density_profile(density: np.ndarray | None) -> np.ndarray | None:
    """A caller's density profile as float32, or None when there is none.

    Raises:
        ValueError: When it is empty, not one-dimensional, or holds a value that is
            negative or not finite.
    """
    if density is None:
        return None
    prof = np.asarray(density, F32)
    if prof.ndim != 1 or prof.size == 0:
        raise ValueError(
            f"a density profile must be a row of one value or more, not of shape {prof.shape}"
        )
    if not np.all(np.isfinite(prof) & (prof >= 0)):
        raise ValueError("a density profile must be finite and 0 or more all along the stroke")
    return prof


def mix_profile(mix: np.ndarray | None, aux: dict[str, np.ndarray] | None) -> np.ndarray | None:
    """A caller's pigment mix as shares that sum to one, or None when no mix is kept.

    A stroke with no mix of its own, laid into accumulators that keep one, is all the first
    pigment.

    Args:
        mix: The mix, `(samples, pigments)`, or None.
        aux: The stroke's extra accumulators, whose pigments the mix must match.

    Returns:
        The shares, `(samples, pigments)`.

    Raises:
        ValueError: When the mix is not two-dimensional, holds a value that is negative or
            not finite, has a sample with no pigment in it, or names another number of
            pigments than `aux` keeps.
    """
    kept = len(pigment_keys(aux))
    if mix is None:
        return np.eye(1, kept, dtype=F32) if kept else None
    shares = np.asarray(mix, F32)
    if shares.ndim != _MIX_RANK or shares.size == 0:
        raise ValueError(f"a mix must be shaped (samples, pigments), not {shares.shape}")
    if not np.all(np.isfinite(shares) & (shares >= 0)):
        raise ValueError("a mix must be finite and 0 or more all along the stroke")
    whole = shares.sum(axis=1, keepdims=True)
    if not np.all(whole > 0):
        raise ValueError("every sample of a mix needs a share of at least one pigment")
    if shares.shape[1] != kept:
        raise ValueError(
            f"the mix has {shares.shape[1]} pigments and aux keeps {kept}: "
            f"open aux with ink_aux(shape, brush, pigments={shares.shape[1]})"
        )
    return shares / whole


def at_stamps(prof: np.ndarray, tr: Trace) -> np.ndarray:
    """A profile interpolated onto the stamps of a stroke; one value holds the whole way."""
    at = np.linspace(0.0, tr.total, len(prof))
    return np.interp(tr.t, at, prof).astype(F32)


def lay_mix(
    aux: dict[str, np.ndarray],
    mix: np.ndarray,
    b: Brush,
    lay: Lay,
    pos: tuple[np.ndarray, np.ndarray],
    wgt: np.ndarray,
) -> None:
    """Lay each pigment's share of a stroke's ink, set-down blot included, into its accumulator.

    Args:
        aux: The extra accumulators; those of the pigments are added to in place.
        mix: The shares, from `mix_profile`.
        b: The brush, its `pool` already scaled to the stroke's density at the start.
        lay: The stroke as laid out.
        pos: Where each sample lands, as `deposit` takes them.
        wgt: The ink each sample deposits, as `deposit` takes it.
    """
    for key, prof in zip(pigment_keys(aux), mix.T, strict=True):
        if not prof.any():
            continue
        deposit(aux[key], None, pos, wgt * at_stamps(prof, lay.tr)[:, None], None, None)
        blot = b.pool * float(prof[0])
        if blot > 0:
            pool(aux[key], replace(b, pool=blot), lay, pos, wgt)


def pigment_densities(
    dens: np.ndarray, aux: dict[str, np.ndarray] | None, b: Brush
) -> list[np.ndarray]:
    """Split one density among the pigments its strokes were mixed from.

    At every pixel the density is shared out as the ink laid there was, so each result is one
    `PigmentLayer`'s density and the results sum to the whole. Where strokes cross, or one
    crosses itself, the pigments of both are there in proportion. The shares are read through
    the brush's own bleed, so the soft edge the bleed wicks out past the bristles is coloured
    by the ink it came from.

    Args:
        dens: The density to split, from `ink_density` over the same strokes.
        aux: The accumulators those strokes were stamped into, from `ink_aux` with
            `pigments` of 2 or more.
        b: The brush they were stamped with, for its bleed.

    Returns:
        One density per pigment, in the order of the mix's columns.

    Raises:
        ValueError: When `aux` keeps no pigments, or is not the density's shape.
    """
    keys = pigment_keys(aux)
    if aux is None or not keys:
        raise ValueError("aux keeps no pigments: open it with ink_aux(shape, brush, pigments=2)")
    if aux[keys[0]].shape != dens.shape:
        raise ValueError(f"a density of shape {dens.shape} on pigments of {aux[keys[0]].shape}")
    laid = [np.maximum(blur(aux[key], b.bleed), F32(0.0)) for key in keys]
    whole = np.sum(laid, axis=0)
    inked = whole > _MIN_INK
    safe = np.where(inked, whole, F32(1.0))
    # Where too little ink lies to read a mix from, the first pigment takes the density.
    return [
        (dens * np.where(inked, ink / safe, F32(k == 0))).astype(F32) for k, ink in enumerate(laid)
    ]
