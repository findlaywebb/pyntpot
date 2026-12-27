"""The line of a stroke: its path resampled, the pressure and the width along it, and its wander.

Key names: `traced`, a path sampled evenly (`resampled`) with its normals; `enters`, whether it came in from off the
paper; `pressure` and `width_along`, with `ended` and `worn`, the parts of each that draw nothing,
`width_times`, a width profile read along it, and
`nib_spent`, a nib's run and reload; `wobble`, the line's own wander, and `wandered`, the path moved by it.

It lays nothing and knows nothing of bristles (`pyntpot.ink.stroke_tip`). `normals`, `ended`, `worn` and
`wandered` also take many strokes at once, each array with the strokes before its own axis.

Invariants: a path shorter than 2.5 pixels is none; the generator is drawn from only for an organic brush, the
pressure's lattice before the wander's.
"""

import numpy as np

from pyntpot.ink.brush import Brush
from pyntpot.ink.noise import F32
from pyntpot.ink.stroke import StrokeProfile, Trace
from pyntpot.ink.tip import fbm1, smooth_path

#: Shortest path, in render pixels, that is worth a stamp.
MIN_PATH_PX = 2.5
#: Fewest points on a path.
MIN_POINTS = 2
#: Fewest samples along one.
MIN_SAMPLES = 3
#: Normals shorter than this are left unscaled.
_MIN_NORMAL = 1e-5
#: How far a reloaded nib takes to swell back, in its own widths: the spent
#: share left at the dip falls by `e` over this distance.
_REFILL_WIDTHS = 2.0
TAU = 6.283
#: The sine wander's wavelength over a turn, in the brush's own pixels.
_WANDER_PX = 33.45


def traced(pts: np.ndarray, b: Brush) -> Trace | None:
    """Resample a path evenly and take its normals, or None when it is too short."""
    even = resampled(pts, b)
    if even is None:
        return None
    t, x, y, total = even
    if b.smooth > 0:
        # Before the tangent, because the fold at a cusp is in the normal.
        x, y = smooth_path(x, y, b.smooth, total / max(len(t) - 1, 1), hold_ends=b.hold_ends)
    return Trace(x, y, *normals(x, y), t, total)


def resampled(pts: np.ndarray, b: Brush) -> tuple[np.ndarray, np.ndarray, np.ndarray, float] | None:
    """The arc length, column and row of even samples along a path, and its length, or None."""
    if len(pts) < MIN_POINTS:
        return None
    d = np.diff(pts, axis=0)
    seg = np.hypot(d[:, 0], d[:, 1])
    total = float(seg.sum())
    if total < MIN_PATH_PX:
        return None
    cum = np.concatenate([[0.0], np.cumsum(seg)])
    n = max(int(total / b.step) + 2, MIN_SAMPLES)
    t = np.linspace(0.0, total, n).astype(F32)
    x = np.interp(t, cum, pts[:, 0]).astype(F32)
    y = np.interp(t, cum, pts[:, 1]).astype(F32)
    return t, x, y, total


def normals(x: np.ndarray, y: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """The unit normals of a path that is sampled evenly."""
    tx = np.gradient(x, axis=-1)
    ty = np.gradient(y, axis=-1)
    ln = np.hypot(tx, ty)
    ln[ln < _MIN_NORMAL] = 1.0
    return (-ty / ln).astype(F32), (tx / ln).astype(F32)


def enters(pts: np.ndarray, shape: tuple[int, ...], b: Brush) -> bool:
    """Whether a path starts on or beyond the accumulator's edge, within one plate pixel.

    Such a stroke came in from off the paper, cut where it crosses the edge: the nib
    was set down beyond it, so its set-down ink and blot are not on this paper.
    """
    h, w = shape[0], shape[1]
    x, y = float(pts[0][0]), float(pts[0][1])
    edge = b.unit
    return x < edge or y < edge or x > w - 1 - edge or y > h - 1 - edge


def pressure(tr: Trace, b: Brush, ph: float, rng: np.random.Generator) -> np.ndarray:
    """Pressure along the stroke: slow variation, set down loaded, lifted to a point."""
    t = tr.t
    if b.organic:
        # The sine pressure comes back every 2 pi press cells; the lattice does not.
        press = 1.0 + b.press * fbm1(t, pressure_cell(b), b, rng)[:, 0]
    else:
        press = 1.0 + b.press * (
            np.sin(ph + t / b.press_cell) * 0.6 + np.sin(ph * 1.7 + t / (b.press_cell * 0.36)) * 0.4
        )
    return ended(press, tr, b, b.load)


def ended(press: np.ndarray, tr: Trace, b: Brush, load: float | np.ndarray) -> np.ndarray:
    """The pressure with a stroke's two ends: set down loaded, lifted to a point."""
    # Both ends taper by pressure, never by opacity, and the lift is capped at a third of the
    # stroke's own length. Many strokes at once have a total each.
    t, total = tr.t, np.asarray(tr.total, np.float64)[..., None]
    lift_px = np.maximum(np.minimum(b.lift, total * 0.34), 1.0).astype(F32)
    ends = np.clip(np.minimum(t, total.astype(F32) - t) / lift_px, 0.0, 1.0) ** 0.7
    # The set-down is a nib touching the paper: a lot of ink in the first few
    # stamps, gone within about a width of travel, not a swelling.
    load_px = b.load_px if b.load_px > 0 else max(b.width * 0.85, 2.0)
    return press * ends * (1.0 + load * np.exp(-t / load_px))


def width_along(tr: Trace, b: Brush, press: np.ndarray, wprof: np.ndarray | None) -> StrokeProfile:
    """The mark's width along the stroke, from pressure, a width profile and a nib's run."""
    return worn(press, b, width_times(tr.t, float(tr.total), wprof))


def width_times(t: np.ndarray, total: float, wprof: np.ndarray | None) -> np.ndarray | None:
    """A width profile read at each sample along a stroke, or None when it says nothing."""
    if wprof is None or len(wprof) <= 1:
        return None
    return np.interp(t, np.linspace(0.0, total, len(wprof)), np.asarray(wprof, F32))


def worn(press: np.ndarray, b: Brush, times: np.ndarray | None) -> StrokeProfile:
    """The width under a pressure, times a profile's own, thinned as a nib runs down."""
    width = b.width * (0.62 + 0.38 * press)
    if times is not None:
        width = width * times
    spent = None
    if b.pen_starve:
        # A nib does not break, it runs down: the line thins over a long run and,
        # at the reload, the spent share eases back over two nib widths
        # (`_REFILL_WIDTHS`). The thinning is put on the width rather
        # than on the pressure because a pen's ink is saturated long before the
        # accumulator is, so darkness alone would not show.
        spent = nib_spent(np.cumsum(press, axis=-1) * b.step, b)
        nib = (1.0 - b.pen_thin * spent).astype(F32)
        width = width * nib
    return StrokeProfile(press, width, spent)


def nib_spent(run: np.ndarray, b: Brush) -> np.ndarray:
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


def wobble(tr: Trace, b: Brush, ph: float, rng: np.random.Generator) -> Trace:
    """The path moved sideways by the line's own slow wander."""
    t = tr.t
    if b.organic:
        # The sine wander comes back every 210 render pixels at the default step,
        # which on a road drawn end to end is the thing the eye picks out first.
        wob = b.wobble * fbm1(t, wander_cell(b), b, rng)[:, 0]
    else:
        wob = b.wobble * (
            np.sin(ph * 2.3 + t / (46.0 * b.step / 0.55)) * 0.6
            + np.sin(ph * 3.1 + t / (15.0 * b.step / 0.55)) * 0.4
        )
    return wandered(tr, wob)


def wandered(tr: Trace, aside: np.ndarray) -> Trace:
    """A path moved sideways at each sample."""
    return Trace(tr.x + tr.nx * aside, tr.y + tr.ny * aside, tr.nx, tr.ny, tr.t, tr.total)


def pressure_cell(b: Brush) -> float:
    """How far apart the changes in an organic brush's pressure are, in render pixels."""
    return TAU * b.press_cell * b.org_mult


def wander_cell(b: Brush) -> float:
    """How far apart the changes in an organic brush's wander are, in render pixels."""
    return TAU * _WANDER_PX * b.unit * b.org_mult
