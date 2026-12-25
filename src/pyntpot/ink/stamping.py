"""The stamp: one stroke's bristles laid into an ink accumulator.

Key names: `stamp`, and `stamp_along` for a stroke whose density or pigments change along it.
A stamp walks a path in render pixels, draws a tip of logical bristles from
the generator, and deposits every bristle's ink bilinearly into the accumulator. It is split
into named steps, each a stage of a stroke: the path (`_trace`), the pressure and width along
it (`_pressure`, `_width`, with a nib's run and reload in `_nib_spent`), the wander
(`_wobble`), the tip (`_draw_tip`, `_sample_tip`), where each bristle lands (`_offsets`) and
what each carries (`_lanes`). What the weights are and how they are deposited is
`pyntpot.ink.deposit`; a density or a pigment mix that changes along the stroke is
`pyntpot.ink.profiles`.

It does not turn an accumulator into density (`pyntpot.ink.pad`) and builds no brush
(`pyntpot.ink.brush`).

Invariants: the generator is drawn from in a fixed order (phase, pressure lattice, wander
lattice, the tip; the lattices only for an organic brush), so one seed gives one stroke; a
path shorter than 2.5 pixels stamps nothing; a path that starts on or beyond the
accumulator's edge (`_enters`) is not set down: it carries no set-down load and no blot.
"""

from dataclasses import replace

import numpy as np

from pyntpot.ink.brush import Brush
from pyntpot.ink.deposit import channels, deposit, pool, weights
from pyntpot.ink.noise import F32
from pyntpot.ink.profiles import Along, at_stamps, density_profile, lay_mix, mix_profile
from pyntpot.ink.stroke import Lay, Sampled, StrokeProfile, Tip, Trace
from pyntpot.ink.tip import fbm1, smooth_path, spread, tip_band, tip_drift, unfold

#: Shortest path, in render pixels, that is worth a stamp.
_MIN_PATH_PX = 2.5
#: Most samples across a tip.
_MAX_TIP_SAMPLES = 512
#: Fewest points on a path.
_MIN_POINTS = 2
#: Normals shorter than this are left unscaled.
_MIN_NORMAL = 1e-5
#: How far a reloaded nib takes to swell back, in its own widths: the spent
#: share left at the dip falls by `e` over this distance.
_REFILL_WIDTHS = 2.0
_TAU = 6.283


def _trace(pts: np.ndarray, b: Brush) -> Trace | None:
    """Resample a path evenly and take its normals, or None when it is too short."""
    if len(pts) < _MIN_POINTS:
        return None
    d = np.diff(pts, axis=0)
    seg = np.hypot(d[:, 0], d[:, 1])
    total = float(seg.sum())
    if total < _MIN_PATH_PX:
        return None
    cum = np.concatenate([[0.0], np.cumsum(seg)])
    n = max(int(total / b.step) + 2, 3)
    t = np.linspace(0.0, total, n).astype(F32)
    x = np.interp(t, cum, pts[:, 0]).astype(F32)
    y = np.interp(t, cum, pts[:, 1]).astype(F32)
    if b.smooth > 0:
        # Before the tangent, because the fold at a cusp is in the normal.
        x, y = smooth_path(x, y, b.smooth, total / max(n - 1, 1), hold_ends=b.hold_ends)
    tx = np.gradient(x)
    ty = np.gradient(y)
    ln = np.hypot(tx, ty)
    ln[ln < _MIN_NORMAL] = 1.0
    nx, ny = (-ty / ln).astype(F32), (tx / ln).astype(F32)
    return Trace(x, y, nx, ny, t, total)


def _enters(pts: np.ndarray, shape: tuple[int, ...], b: Brush) -> bool:
    """Whether a path starts on or beyond the accumulator's edge, within one plate pixel.

    Such a stroke came in from off the paper, cut where it crosses the edge: the nib
    was set down beyond it, so its set-down ink and blot are not on this paper.
    """
    h, w = shape[0], shape[1]
    x, y = float(pts[0][0]), float(pts[0][1])
    edge = b.unit
    return x < edge or y < edge or x > w - 1 - edge or y > h - 1 - edge


def _pressure(tr: Trace, b: Brush, ph: float, rng: np.random.Generator) -> np.ndarray:
    """Pressure along the stroke: slow variation, set down loaded, lifted to a point."""
    t = tr.t
    if b.organic:
        # The sine pressure comes back every 2 pi press cells; the lattice does not.
        press = 1.0 + b.press * fbm1(t, _TAU * b.press_cell * b.org_mult, b, rng)[:, 0]
    else:
        press = 1.0 + b.press * (
            np.sin(ph + t / b.press_cell) * 0.6 + np.sin(ph * 1.7 + t / (b.press_cell * 0.36)) * 0.4
        )
    # Set down loaded, lift to a point. Both ends taper by pressure, never by
    # opacity, and the lift is capped at a third of the stroke's own length.
    lift_px = max(min(b.lift, tr.total * 0.34), 1.0)
    ends = np.clip(np.minimum(t, tr.total - t) / lift_px, 0.0, 1.0) ** 0.7
    # The set-down is a nib touching the paper: a lot of ink in the first few
    # stamps, gone within about a width of travel, not a swelling.
    load_px = b.load_px if b.load_px > 0 else max(b.width * 0.85, 2.0)
    return press * ends * (1.0 + b.load * np.exp(-t / load_px))


def _width(tr: Trace, b: Brush, press: np.ndarray, wprof: np.ndarray | None) -> StrokeProfile:
    """The mark's width along the stroke, from pressure, a width profile and a nib's run."""
    width = b.width * (0.62 + 0.38 * press)
    if wprof is not None and len(wprof) > 1:
        width = width * np.interp(
            tr.t, np.linspace(0.0, tr.total, len(wprof)), np.asarray(wprof, F32)
        )
    spent = None
    if b.pen_starve:
        # A nib does not break, it runs down: the line thins over a long run and,
        # at the reload, the spent share eases back over two nib widths
        # (`_REFILL_WIDTHS`). The thinning is put on the width rather
        # than on the pressure because a pen's ink is saturated long before the
        # accumulator is, so darkness alone would not show.
        spent = _nib_spent(np.cumsum(press) * b.step, b)
        nib = (1.0 - b.pen_thin * spent).astype(F32)
        width = width * nib
    return StrokeProfile(press, width, spent)


def _nib_spent(run: np.ndarray, b: Brush) -> np.ndarray:
    """How much of its load a nib has spent at each stamp, from 0 full to under 1.

    `run` is the distance travelled, weighted by pressure; the nib is dipped every
    `dip_px` of it. A fresh load falls as `exp(-since / run_px)` from the last dip.
    A dip does not refill the line in one stamp: the share spent by the dip,
    `carried`, eases away over a few nib widths (`exp(-since / (_REFILL_WIDTHS *
    width))`), and the two combine as `1 - load * (1 - carried * ease)`. The
    result is continuous at every dip, not only the first, and never reaches 1,
    so the line swells back rather than stepping. With a reservoir shorter than
    the refill, each dip carries more than the last, towards
    `at_dip / (1 - (1 - at_dip) * exp(-dip_px / refill_px))`.
    """
    dips, since = np.divmod(run, b.dip_px)
    refill_px = max(_REFILL_WIDTHS * b.width, 1e-6)
    at_dip = -np.expm1(-b.dip_px / b.run_px)
    # The share carried into the k-th load: at_dip * (1 + c + ... + c**(k-1)),
    # with c the share of a carry still left, and still in the load, a dip on.
    log_c = -b.dip_px * (1.0 / b.run_px + 1.0 / refill_px)
    carried = at_dip * np.expm1(dips * log_c) / np.expm1(log_c)
    load = np.exp(-since / b.run_px)
    return 1.0 - load * (1.0 - carried * np.exp(-since / refill_px))


def _wobble(tr: Trace, b: Brush, ph: float, rng: np.random.Generator) -> Trace:
    """The path moved sideways by the line's own slow wander."""
    t = tr.t
    if b.organic:
        # The sine wander comes back every 210 render pixels at the default step,
        # which on a road drawn end to end is the thing the eye picks out first.
        wob = b.wobble * fbm1(t, _TAU * 33.45 * b.unit * b.org_mult, b, rng)[:, 0]
    else:
        wob = b.wobble * (
            np.sin(ph * 2.3 + t / (46.0 * b.step / 0.55)) * 0.6
            + np.sin(ph * 3.1 + t / (15.0 * b.step / 0.55)) * 0.4
        )
    return Trace(tr.x + tr.nx * wob, tr.y + tr.ny * wob, tr.nx, tr.ny, t, tr.total)


def _draw_tip(t: np.ndarray, b: Brush, rng: np.random.Generator) -> Tip:
    """Draw the tip as a handful of logical bristles.

    This is the pattern, not the sampling. A real brush has two or three heavy
    tines and some fine ones, so a low-frequency profile clumps them rather
    than leaving a comb.
    """
    m = max(b.bristles, 2)
    u_log = np.linspace(-1.0, 1.0, m)
    keep = (rng.random(m) > b.gap).astype(np.float64)
    clump = 0.55 + 0.45 * np.sin(
        float(rng.random()) * _TAU + u_log * float(rng.uniform(2.2, 5.5)) * 3.14
    )
    tex = b.texture
    bw_log = (rng.random(m) * 0.55 + 0.62) * keep * ((1.0 - tex) + tex * clump)
    drift_log = tip_drift(m, b, rng)
    fp_log = rng.random(m) * _TAU
    fq_log = rng.random(m) * 0.6 + 0.7
    # Each bristle sets off with its own load, and the fat ones carry more, so
    # the light bristles give out first as the brush runs down.
    res_log = (0.55 + 0.9 * rng.random(m)) * (0.5 + 0.5 * bw_log) if b.starve else None
    dir_ph = rng.random(3) * _TAU if b.dir_dry else None
    jit_log = along_log = None
    if b.organic:
        jit_log, along_log = _organic_fields(t, m, b, rng)
    return Tip(m, u_log, bw_log, drift_log, fp_log, fq_log, res_log, dir_ph, jit_log, along_log)


def _organic_fields(
    t: np.ndarray, m: int, b: Brush, rng: np.random.Generator
) -> tuple[np.ndarray, np.ndarray]:
    """The lattice drift and break per bristle, in place of the two sines.

    The sine drift sideways is one wavelength shared by the whole tip, so the
    streaks breathe together, and the sine break's per-bristle frequencies beat
    against each other into a long repeat. Drawn per logical bristle and
    spread across the tip by the caller.
    """
    jit_log = fbm1(t, _TAU * 62.0 * b.unit * b.org_mult, b, rng, m)
    if b.coherence > 0:
        # The same sharing as the sine's phases, and for the same reason:
        # each bristle's drift is its own field, and neighbours can be driven
        # apart far enough to cross. Rescaled to the spread it had, because
        # smoothing independent fields together flattens them and the point
        # is who drifts with whom, not how far. Only the spread about the
        # stroke's own mean is rescaled: smoothing across the tip leaves that
        # mean where it was, and a stroke shorter than a lattice cell has a
        # field nearly constant along it, so rescaling the mean too would blow
        # it up into a sideways shift of the whole stroke, which closes a small
        # letter's bowl.
        was = float(jit_log.std())
        jit_log = tip_band(jit_log, b.coherence * m)
        mean = F32(jit_log.mean())
        jit_log = mean + (jit_log - mean) * F32(was / max(float(jit_log.std()), 1e-6))
    along_log = fbm1(t, _TAU * 24.0 * b.unit * b.org_mult, b, rng, m)
    return jit_log, along_log


def _sample_tip(tip: Tip, b: Brush, width: np.ndarray) -> Sampled:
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
    reach = mean_w + 4.0 * b.jitter if b.coherence > 0 else mean_w
    m_hi = int(min(max(tip.m, reach / max(b.profile_px, 0.1) + 2), _MAX_TIP_SAMPLES))
    u = np.linspace(-1.0, 1.0, m_hi).astype(F32)
    bw = np.interp(u, tip.u_log, tip.bw_log).astype(F32)
    dc = np.interp(u, tip.u_log, tip.drift_log[0]).astype(F32)
    ds = np.interp(u, tip.u_log, tip.drift_log[1]).astype(F32)
    fp = np.interp(u, tip.u_log, tip.fp_log).astype(F32)
    fq = np.interp(u, tip.u_log, tip.fq_log).astype(F32)
    res0 = np.interp(u, tip.u_log, tip.res_log).astype(F32) if tip.res_log is not None else None
    prof = ((1.0 - 0.32 * np.abs(u)) ** 1.3).astype(F32)
    if b.solid > 0:
        # A loaded pen or fine liner: a flat core the bristles sit on top of.
        prof = prof * (1.0 - b.solid) + b.solid * np.clip((1.0 - np.abs(u)) * 6.0, 0.0, 1.0)
        bw = bw * (1.0 - b.solid) + b.solid
    return Sampled(m_hi, u, bw, dc, ds, fp, fq, res0, prof, mean_w)


def _offsets(tr: Trace, ink: StrokeProfile, tip: Tip, smp: Sampled, b: Brush) -> np.ndarray:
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
    base = smp.u[None, :] * ink.width[:, None] * F32(0.5)
    off = base + jitter
    if b.coherence > 0:
        off = unfold(off, base, jitter)
    return off


def _lanes(tr: Trace, tip: Tip, smp: Sampled, b: Brush) -> np.ndarray:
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
    lane = (smp.bw[None, :] * along).astype(F32)
    if b.band_px > 0 and smp.mean_w > 0:
        # Held to what a mark this wide can show, so the bristle weights, the
        # dropped lanes and the break texture are all bandlimited together. The
        # stroke's own length is untouched, and so are the deposit positions:
        # the mark keeps its width and its edge.
        lane = tip_band(lane, b.band_px * b.unit * smp.m_hi / smp.mean_w)
    if b.contrast != 1.0:
        # How hard the lanes are, about the tip's own mean, so the knob moves
        # the streaking and not the mark's profile or how much ink it carries.
        mid = lane.mean(axis=1, keepdims=True)
        lane = np.maximum(mid + (lane - mid) * b.contrast, F32(0.0))
    return lane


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
    tr = _trace(pts, b)
    if tr is None:
        return
    if _enters(pts, acc.shape, b):
        b = replace(b, load=0.0, pool=0.0)
    ph = float(rng.random()) * _TAU
    ink = _width(tr, b, _pressure(tr, b, ph, rng), along.width)
    tr = _wobble(tr, b, ph, rng)
    tip = _draw_tip(tr.t, b, rng)
    smp = _sample_tip(tip, b, ink.width)
    lay = Lay(tr, ink, tip, smp, _offsets(tr, ink, tip, smp, b))
    laid = weights(lay, _lanes(tr, tip, smp, b), b)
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
