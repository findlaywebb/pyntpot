"""The tip of a stroke: its bristles, drawn, sampled across, and carried along the line.

Key names: `draw_tip`, the logical bristles, with `bristle_weights` and `bristle_loads`, what each weighs
and carries, and `organic_fields`, their drift and break, the drift part shared (`shared_drift`); `sample_tip`, the
tip sampled at sub-pixel spacing, with `samples_across` and `cored`, its count and its profile; `offsets`, where
each sample lands sideways of the path; `lanes`, what each carries.

It lays nothing: what a sample weighs on the paper is `pyntpot.ink.deposit`'s. `offsets` and `lanes` also take
many strokes at once, each array with the strokes before its own axes.

Invariants: the generator is drawn from in a fixed order, the lattices last and only for an organic brush.
"""

from collections.abc import Callable

import numpy as np

from pyntpot.ink.brush import Brush
from pyntpot.ink.noise import F32
from pyntpot.ink.stroke import Sampled, StrokeProfile, Tip, Trace
from pyntpot.ink.stroke_path import TAU
from pyntpot.ink.tip import band_each, fbm1, spread, tip_band, tip_drift, unfold

#: The least and most turns, over pi, that a tip's clumps of bristles make from its middle to its side.
CLUMPS = (2.2, 5.5)
#: Most samples across a tip.
_MAX_TIP_SAMPLES = 512
#: The sines' wavelengths over a turn, in the brush's own pixels: a bristle's drift, and its break.
_DRIFT_PX, _BREAK_PX = 62.0, 24.0


def draw_tip(t: np.ndarray, b: Brush, rng: np.random.Generator) -> Tip:
    """Draw the tip as a handful of logical bristles.

    This is the pattern, not the sampling. A real brush has two or three heavy
    tines and some fine ones, so a low-frequency profile clumps them rather
    than leaving a comb.
    """
    m = max(b.bristles, 2)
    u_log = np.linspace(-1.0, 1.0, m)
    gaps, turn, slant = rng.random(m), float(rng.random()), float(rng.uniform(*CLUMPS))
    bw_log = bristle_weights(u_log, (gaps, rng.random(m)), (turn, slant), b)
    drift_log = tip_drift(m, b, rng)
    fp_log = rng.random(m) * TAU
    fq_log = rng.random(m) * 0.6 + 0.7
    res_log = bristle_loads(rng.random(m), bw_log) if b.starve else None
    dir_ph = rng.random(3) * TAU if b.dir_dry else None
    jit_log = along_log = None
    if b.organic:
        jit_log, along_log = organic_fields(t, m, b, rng)
    return Tip(m, u_log, bw_log, drift_log, fp_log, fq_log, res_log, dir_ph, jit_log, along_log)


def bristle_weights(
    u_log: np.ndarray,
    drawn: tuple[np.ndarray, np.ndarray],
    clumped: tuple[float | np.ndarray, float | np.ndarray],
    b: Brush,
) -> np.ndarray:
    """What each bristle weighs, from a draw for its gap, one for its weight, and the clumps' own two."""
    gaps, weighs = drawn
    turn, slant = clumped
    keep = (gaps > b.gap).astype(np.float64)
    clump = 0.55 + 0.45 * np.sin(turn * TAU + u_log * slant * 3.14)
    return (weighs * 0.55 + 0.62) * keep * ((1.0 - b.texture) + b.texture * clump)


def bristle_loads(drawn: np.ndarray, bw_log: np.ndarray) -> np.ndarray:
    """The ink each bristle sets off with.

    The fat ones carry more, so the light bristles give out first as the brush runs down.
    """
    return (0.55 + 0.9 * drawn) * (0.5 + 0.5 * bw_log)


def organic_fields(
    t: np.ndarray, m: int, b: Brush, rng: np.random.Generator
) -> tuple[np.ndarray, np.ndarray]:
    """The lattice drift and break per bristle, in place of the two sines.

    The sine drift sideways is one wavelength shared by the whole tip, so the
    streaks breathe together, and the sine break's per-bristle frequencies beat
    against each other into a long repeat. Drawn per logical bristle and
    spread across the tip by the caller.
    """
    jit_log = fbm1(t, drift_cell(b), b, rng, m)
    if b.coherence > 0:
        jit_log = shared_drift(jit_log, b, lambda how, field: how(field))
    along_log = fbm1(t, break_cell(b), b, rng, m)
    return jit_log, along_log


def shared_drift(
    field: np.ndarray,
    b: Brush,
    reduced: Callable[[Callable[..., np.ndarray], np.ndarray], np.ndarray],
) -> np.ndarray:
    """Each bristle's drift, shared in part with its neighbours.

    The same sharing as the sine's phases, and for the same reason: each bristle's drift is
    its own field, and neighbours can be driven apart far enough to cross. Rescaled to the
    spread it had, because smoothing independent fields together flattens them and the point
    is who drifts with whom, not how far. Only the spread about the stroke's own mean is
    rescaled: smoothing across the tip leaves that mean where it was, and a stroke shorter
    than a lattice cell has a field nearly constant along it, so rescaling the mean too would
    blow it up into a sideways shift of the whole stroke, which closes a small letter's bowl.

    Args:
        field: The drift, `(samples, bristles)`, or many strokes of it.
        b: The brush.
        reduced: Takes `np.mean` or `np.std` and a field, and gives each stroke's own.
    """
    m = field.shape[-1]
    was = np.asarray(reduced(np.std, field), np.float64)
    banded = tip_band(field.reshape(-1, m), b.coherence * m).reshape(field.shape)
    mean = np.asarray(reduced(np.mean, banded), F32)[..., None, None]
    now = np.asarray(reduced(np.std, banded), np.float64)
    return mean + (banded - mean) * (was / np.maximum(now, 1e-6)).astype(F32)[..., None, None]


def sample_tip(tip: Tip, b: Brush, width: np.ndarray) -> Sampled:
    """Sample the tip across at sub-pixel spacing.

    A wide brush is then a continuous edge rather than a row of separate
    lines, and no step shows. It is sampled across the tip's own width plus the
    room the drift needs: two bristles a nominal spacing apart can be driven
    twice that apart, and a sampling that only covers the nominal width leaves
    the stretched places with gaps between deposits, which is a light lane by a
    different route. The drift is only counted when it is coherent, so a tip
    with no coherence is sampled across its nominal width alone.
    """
    mean_w = float(np.mean(width))
    m_hi = samples_across(tip.m, mean_w, b)
    u = np.linspace(-1.0, 1.0, m_hi).astype(F32)
    bw = np.interp(u, tip.u_log, tip.bw_log).astype(F32)
    dc = np.interp(u, tip.u_log, tip.drift_log[0]).astype(F32)
    ds = np.interp(u, tip.u_log, tip.drift_log[1]).astype(F32)
    fp = np.interp(u, tip.u_log, tip.fp_log).astype(F32)
    fq = np.interp(u, tip.u_log, tip.fq_log).astype(F32)
    res0 = np.interp(u, tip.u_log, tip.res_log).astype(F32) if tip.res_log is not None else None
    prof, bw = cored(u, bw, b)
    return Sampled(m_hi, u, bw, dc, ds, fp, fq, res0, prof, mean_w)


def cored(u: np.ndarray, bw: np.ndarray, b: Brush) -> tuple[np.ndarray, np.ndarray]:
    """The tip's profile across, and its bristles' weights over any flat core."""
    prof = ((1.0 - 0.32 * np.abs(u)) ** 1.3).astype(F32)
    if b.solid > 0:
        # A loaded pen or fine liner: a flat core the bristles sit on top of.
        prof = prof * (1.0 - b.solid) + b.solid * np.clip((1.0 - np.abs(u)) * 6.0, 0.0, 1.0)
        bw = bw * (1.0 - b.solid) + b.solid
    return prof, bw


def offsets(tr: Trace, ink: StrokeProfile, tip: Tip, smp: Sampled, b: Brush) -> np.ndarray:
    """Where each sample across the tip sits, sideways of the path, at every stamp."""
    if tip.jit_log is not None:
        jitter = b.jitter * spread(tip.jit_log, tip.u_log, smp.u)
    else:
        # The sine drift, written as a quadrature pair so the phase can be
        # shared across the tip: `dc` and `ds` are the cosine and sine of one
        # bristle's phase and square to 1, so the amplitude is the brush's own
        # and the sharing decides only who drifts with whom.
        phase = (tr.t / (62.0 * b.unit)).astype(F32)
        jitter = b.jitter * (
            smp.dc[None, :] * np.sin(phase)[:, None] + smp.ds[None, :] * np.cos(phase)[:, None]
        )
    base = smp.u * ink.width[..., None] * F32(0.5)
    off = base + jitter
    if b.coherence > 0:
        off = unfold(off, base, jitter)
    return off


def lanes(tr: Trace, tip: Tip, smp: Sampled, b: Brush) -> np.ndarray:
    """The tip's lanes: what the bristles weigh and where the brush is breaking.

    Each bristle carries and loses ink as it goes, and on a dry brush it lifts
    off the paper entirely for a stretch: that is where the mark breaks. This is
    everything that varies across the mark apart from its own shape.
    """
    if tip.along_log is not None:
        along = 0.5 + 0.5 * spread(tip.along_log, tip.u_log, smp.u)
    else:
        along = 0.5 + 0.5 * np.sin(
            smp.fp[None, :] + tr.t[:, None] * smp.fq[None, :] / (24.0 * b.unit)
        )
    cut = b.dry * 0.5
    along = np.clip((along - cut) / max(1.0 - cut, 1e-3), 0.0, 1.0)
    along = (1.0 - b.texture) + b.texture * along
    lane = (smp.bw[..., None, :] * along).astype(F32)
    if b.band_px > 0:
        # Held to what a mark this wide can show, so the bristle weights, the
        # dropped lanes and the break texture are all bandlimited together. The
        # stroke's own length is untouched, and so are the deposit positions:
        # the mark keeps its width and its edge.
        lane = band_each(lane, b.band_px * b.unit * smp.m_hi, smp.mean_w)
    if b.contrast != 1.0:
        # How hard the lanes are, about the tip's own mean, so the knob moves
        # the streaking and not the mark's profile or how much ink it carries.
        mid = lane.mean(axis=-1, keepdims=True)
        lane = np.maximum(mid + (lane - mid) * b.contrast, F32(0.0))
    return lane


def samples_across(bristles: int, mean_width: float, b: Brush) -> int:
    """How many samples a tip that wide is taken at."""
    reach = mean_width + 4.0 * b.jitter if b.coherence > 0 else mean_width
    return int(min(max(bristles, reach / max(b.profile_px, 0.1) + 2), _MAX_TIP_SAMPLES))


def drift_cell(b: Brush) -> float:
    """How far apart the changes in a bristle's drift are, in render pixels."""
    return TAU * _DRIFT_PX * b.unit * b.org_mult


def break_cell(b: Brush) -> float:
    """How far apart a bristle's breaks are, in render pixels."""
    return TAU * _BREAK_PX * b.unit * b.org_mult
