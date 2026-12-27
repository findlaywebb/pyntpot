"""The deposit: what each sample of a stroke carries, and laying it into the accumulators.

Key names: `weights`, the ink each sample deposits; `channels`, those weights for the ink, the
reservoir and the break-texture accumulators; `deposit`, the bilinear splat into them; `pool`,
the blot where a nib touches down, laid only where the stroke's set-down lays ink
(`blot_share`, from `nib_cover`; a thin nib's grown by up to a pixel, `ink_cover`).

`weights`, `channels` and `ink_cover` also take many strokes at once, each array of the `Lay` with the
strokes before its own axes, and give each what it would have alone.

It draws no random numbers and builds no path: it reads the `Lay` that `pyntpot.ink.stamping`
has laid out. It does not saturate or gate the accumulator (`pyntpot.ink.pad`).

Invariants: the reservoir and break channels exist only when the caller's `aux` carries the
matching accumulator; a brush off the reservoir sharing an accumulator with one on it reads
as full, and one off the directional break lays half its weight into the break channel.
"""

import math
from collections.abc import Iterator

import numpy as np

from pyntpot.ink.brush import Brush
from pyntpot.ink.noise import F32
from pyntpot.ink.stroke import Lay

#: Fewest samples across a tip for the strip of tip each one stands on.
_MIN_STRIP = 2
_TAU = 6.283
#: The share of a pixel the nib's cover, grown by a pixel, must reach for the set-down
#: blot to lie there whole: a nib a pixel wide splits itself between two rows of pixels,
#: and the bilinear splat gives the rows either side a share too.
_FULL_COVER = 0.125
#: The widths, in render pixels, across which a nib's cover for the blot stops being grown by
#: a pixel: at or under the first it is grown whole (on its inked paper alone such a nib's
#: blot would keep about two thirds of its ink), at or over the second not at all, so its
#: blot lies on no paper its ink does not reach, and between them the grown band's share
#: fades (`_GROW_FADE_POWER`), so the blot's ink has no step in width.
_GROW_FADE_PX = (2.5, 3.5)
#: The power the grown band's weight falls by across `_GROW_FADE_PX`, from 1 to 0. The band
#: holds more ink the wider the nib, so a weight falling in a straight line, or eased at both
#: ends, takes it away faster than the nib's own cover adds ink and the blot's ink dips
#: (by 0.06 and 0.12 on a `MAJ6-e` pen); falling as the 1.5 power, it does not.
_GROW_FADE_POWER = 1.5


def weights(lay: Lay, lane: np.ndarray, b: Brush) -> np.ndarray:
    """The ink each sample deposits.

    Ink per stamp is normalised against the sampling, so the darkness numbers
    mean the same thing whatever the step and the profile spacing are set to.
    `unit` is in there because what the accumulator holds is a thickness and
    not a count: on a grid twice as fine the same mark is spread across twice
    as many pixels of tip, and without the factor it comes out half as dark.
    """
    smp, off = lay.smp, lay.off
    norm = (b.step / 0.55) * (lay.tip.m / smp.m_hi) * b.unit
    wgt = (smp.prof * lane * lay.ink.press[..., None] * b.darkness * norm).astype(F32)
    if b.coherence > 0 and smp.m_hi > _MIN_STRIP:
        # Each sample carries the strip of tip it actually stands on, not an
        # equal share of it. Once the bristles drift the samples are no longer
        # evenly spaced, and an equal share per sample turns every bunch into a
        # dark filament and every spread into a light one, which is the rest of
        # the streaking after the fold is gone. The strips sum to about the
        # tip's own width, so the mark carries about the ink equal shares would.
        span = np.empty_like(off)
        span[..., 1:-1] = (off[..., 2:] - off[..., :-2]) * F32(0.5)
        span[..., 0] = off[..., 1] - off[..., 0]
        span[..., -1] = off[..., -1] - off[..., -2]
        wgt = wgt * (span * F32(smp.m_hi - 1) / np.maximum(lay.ink.width[..., None], 1e-6))
    if lay.ink.spent is not None:
        # And it lightens with it, by about half as much again: what the eye
        # reads on a pen line is the width, not the black.
        wgt = (wgt * (1.0 - 0.5 * b.pen_thin * lay.ink.spent)[..., None]).astype(F32)
    return wgt


def spend(lay: Lay, wgt: np.ndarray, b: Brush) -> tuple[np.ndarray, np.ndarray]:
    """The weights after the reservoir, and what the reservoir held under them.

    Ink is spent with the distance travelled, weighted by pressure, so pressing
    harder spends it faster; each bristle falls at the same rate from its own
    starting load. `dip_px` is the reload: the seam it leaves is what makes a
    long line look drawn.

    Source: `ink-reservoir` in docs/explanation/references.md.
    """
    phase = np.mod(np.cumsum(lay.ink.press, axis=-1) * b.step, b.dip_px)[..., None]
    res0 = lay.smp.res0
    assert res0 is not None
    res = np.clip(
        b.res_floor + (1.0 - b.res_floor) * res0[..., None, :] * np.exp(-phase / b.run_px), 0.0, 1.3
    ).astype(F32)
    wgt = (wgt * (b.knee + (1.0 - b.knee) * res)).astype(F32)
    return wgt, (wgt * res).astype(F32)


def break_texture(lay: Lay, wgt: np.ndarray, b: Brush) -> np.ndarray:
    """The break texture, in the stroke's own frame.

    It runs `dir_elong` times longer along the mark than across it, so a dry
    brush leaves scratches running with the line rather than blotches sitting
    on it. Clipped rather than scaled, so the texture keeps its flats: the
    splat averages it once and the gate would otherwise read a grey mush.
    """
    dir_ph = lay.tip.dir_ph
    assert dir_ph is not None
    kx = F32(_TAU / max(b.dir_cell * b.dir_elong, 1.0))
    ky = F32(_TAU / max(b.dir_cell, 1.0))
    sl = lay.tr.t[..., None] * kx
    ph = dir_ph[..., None, None]
    ul = lay.off * ky
    tex_d = (
        0.50 * np.sin(sl + ul * 0.85 + ph[..., 0, :, :])
        + 0.30 * np.sin(sl * 2.3 - ul * 1.7 + ph[..., 1, :, :])
        + 0.20 * np.sin(sl * 0.55 + ul * 0.4 + ph[..., 2, :, :])
    )
    return (wgt * np.clip(0.5 + 0.85 * tex_d, 0.0, 1.0)).astype(F32)


def channels(
    lay: Lay, wgt: np.ndarray, aux: dict[str, np.ndarray] | None, b: Brush
) -> tuple[np.ndarray, np.ndarray | None, np.ndarray | None]:
    """The ink, the reservoir and the break texture, as the weights each deposits.

    Returns:
        The ink's weights, and those for the `res` and `tooth` accumulators,
        each None when the brush has no such accumulator to fill.
    """
    wgt_r = wgt_t = None
    if aux is not None and "res" in aux and not b.starve:
        # A brush sharing an accumulator with one that is on the reservoir but
        # not on it itself reads as full, never as empty.
        wgt_r = wgt
    if aux is not None and "tooth" in aux and not b.dir_dry:
        wgt_t = (wgt * F32(0.5)).astype(F32)
    if b.starve and aux is not None:
        wgt, wgt_r = spend(lay, wgt, b)
    if b.dir_dry and aux is not None:
        wgt_t = break_texture(lay, wgt, b)
    return wgt, wgt_r, wgt_t


def deposit(
    acc: np.ndarray,
    aux: dict[str, np.ndarray] | None,
    pos: tuple[np.ndarray, np.ndarray],
    wgt: np.ndarray,
    wgt_r: np.ndarray | None,
    wgt_t: np.ndarray | None,
) -> None:
    """Deposit the weights bilinearly.

    Rounding to the nearest pixel instead would put steps and stair-edges in
    the mark. A corner that falls off the accumulator is dropped.
    """
    h, w = acc.shape
    # One flat index into flat views, because `np.add.at` with a flat index is several
    # times faster than with a row and column pair; it adds the same values in the same
    # order either way. An accumulator that is not C-contiguous at the plate's shape (a
    # caller's own view) has no flat view, so then the pair is used.
    targets = [acc]
    if aux is not None and wgt_r is not None:
        targets.append(aux["res"])
    if aux is not None and wgt_t is not None:
        targets.append(aux["tooth"])
    flat = all(t.flags.c_contiguous and t.shape == (h, w) for t in targets)
    views = [t.reshape(-1) for t in targets] if flat else targets
    weights = [wgt] + [g for g in (wgt_r, wgt_t) if g is not None and aux is not None]
    for iy, ix, wx, wy, keep in corners(pos, (h, w)):
        at = (iy * w + ix).ravel() if flat else (iy.ravel(), ix.ravel())
        for view, g in zip(views, weights, strict=True):
            # The mask is multiplied last so an on-grid corner deposits the same bits.
            np.add.at(view, at, (g * wx * wy * keep).ravel())


def corners(
    pos: tuple[np.ndarray, np.ndarray], shape: tuple[int, int]
) -> Iterator[tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]]:
    """The four pixels each sample's ink is shared between, in the order they are laid.

    Yields:
        For each corner its row and column, held inside `shape`; the sample's share across and down;
        and whether the pixel is on the accumulator, which drops the ink of one that is not.
    """
    h, w = shape
    px, py = pos
    fx0 = np.floor(px)
    fy0 = np.floor(py)
    ax = (px - fx0).astype(F32)
    ay = (py - fy0).astype(F32)
    ix0 = fx0.astype(np.int32)
    iy0 = fy0.astype(np.int32)
    for dy in (0, 1):
        wy = ay if dy else (1.0 - ay)
        iy = np.clip(iy0 + dy, 0, h - 1).astype(np.intp)
        for dx in (0, 1):
            wx = ax if dx else (1.0 - ax)
            ix = np.clip(ix0 + dx, 0, w - 1)
            keep = (iy0 + dy >= 0) & (iy0 + dy < h) & (ix0 + dx >= 0) & (ix0 + dx < w)
            yield iy, ix, wx, wy, keep


def pool(
    acc: np.ndarray, b: Brush, lay: Lay, pos: tuple[np.ndarray, np.ndarray], wgt: np.ndarray
) -> None:
    """Leave a blot where the stroke starts, on the paper the stroke's own ink covers.

    Tighter and denser than a swelling, so it reads as the first touch rather
    than a bulge in the line. The Gaussian is cut at three radii, where it has faded to
    1.1% at the side of the span, so the blot has no square edge. Its radius grows
    with the pen, and it has a floor of 1.2 px, so on its own it would reach past
    the nib and ring the ink with grey; it is laid only where the samples that
    carry ink pass (`blot_share`), so it darkens the start of the stroke and,
    on a nib 3.5 render px wide or wider, none of the paper round it. A thinner
    nib's share is grown by a pixel, in full at 2.5 px and under and fading to
    nothing at 3.5 px, which reaches at most a pixel and a half past its ink.

    Args:
        acc: The accumulator, added to in place.
        b: The brush.
        lay: The stroke as laid out, for where it starts and how wide the nib is.
        pos: Where each sample of the stroke lands, as `deposit` takes them.
        wgt: The ink each sample deposits, as `deposit` takes it: a sample that
            lays none (the zero pressure at the very start) is not under the nib.
    """
    h, w = acc.shape
    span, whole = blot(b)
    cy, cx = round(float(lay.tr.y[0])), round(float(lay.tr.x[0]))
    y0, y1 = max(cy - span, 0), min(cy + span + 1, h)
    x0, x1 = max(cx - span, 0), min(cx + span + 1, w)
    if y1 <= y0 or x1 <= x0:
        return
    blob = whole[y0 - cy + span : y1 - cy + span, x0 - cx + span : x1 - cx + span]
    cover = nib_cover(lay, pos, wgt > 0, (y0, y1, x0, x1))
    acc[y0:y1, x0:x1] += blob * blot_share(cover, b.width)


def blot(b: Brush) -> tuple[int, np.ndarray]:
    """How far a brush's blot reaches, in whole pixels, and the blot, before the paper cuts it."""
    r = max(b.width * b.pool_radius_frac, 1.2)
    span = math.ceil(r * 3)
    away = np.arange(-span, span + 1)
    xx, yy = away[None, :], away[:, None]
    return span, np.exp(-(xx * xx + yy * yy) / (2 * r * r)).astype(F32) * b.pool * b.pool_gain


def blot_share(cover: np.ndarray, width: float) -> np.ndarray:
    """The share of the blot each pixel takes, from 0 to 1, given the nib's cover.

    On its own cover, a pixel covered `_FULL_COVER` or more takes the blot whole,
    one covered less a share in proportion, and one its inked samples do not
    reach nothing. A nib 2.5 render px wide or thinner (`_GROW_FADE_PX`) takes
    `ink_cover` instead, its cover grown by a pixel, which reaches at most a
    pixel and a half past its ink; a nib 3.5 px wide or wider takes its own
    cover alone, so its blot lies only on paper its own ink lies on. Between
    them the share is the own cover's plus the grown band's times a weight that
    falls from 1 to 0 (`_GROW_FADE_POWER`), so the blot's ink is continuous and
    does not fall as the nib widens, and a nib under 3.5 px keeps a faint rim a
    pixel wide.

    Args:
        cover: The nib's cover of the window, from `nib_cover`.
        width: The nib's width, in render pixels.

    Returns:
        The share, the window's shape.
    """
    own = np.minimum(cover * F32(1.0 / _FULL_COVER), F32(1.0))
    lo, hi = _GROW_FADE_PX
    fade = min(max((hi - width) / (hi - lo), 0.0), 1.0) ** _GROW_FADE_POWER
    if fade == 0.0:
        return own
    return own + F32(fade) * (ink_cover(cover) - own)


def ink_cover(cover: np.ndarray) -> np.ndarray:
    """The paper the stroke's own ink lies on, from 0 to 1, given the nib's cover.

    The ink reaches a pixel past the nib, by the bilinear splat and the bleed, and
    a nib a pixel or two wide covers no pixel whole: laid on the nib's cover alone,
    such a pen's blot would keep a tenth to a fifth of its ink and little of its
    dark centre. So the cover is grown by a pixel each way (the most of it in each 3 by 3
    neighbourhood), and a pixel with `_FULL_COVER` of that or more takes the blot
    whole; the rest take their share in proportion, and a pixel more than a pixel
    from the nib's path takes nothing.

    Args:
        cover: The nib's cover of the window, from `nib_cover`.

    Returns:
        The share of the blot each pixel takes, the window's shape.
    """
    c = np.pad(cover, [(0, 0)] * (cover.ndim - 2) + [(1, 1), (1, 1)])
    rows = np.maximum(np.maximum(c[..., :-2, :], c[..., 1:-1, :]), c[..., 2:, :])
    grown = np.maximum(np.maximum(rows[..., :-2], rows[..., 1:-1]), rows[..., 2:])
    return np.minimum(grown * F32(1.0 / _FULL_COVER), F32(1.0))


def nib_cover(
    lay: Lay,
    pos: tuple[np.ndarray, np.ndarray],
    live: np.ndarray,
    box: tuple[int, int, int, int],
) -> np.ndarray:
    """How much of each pixel in `box` the nib passes over as it sets down, from 0 to 1.

    Each sample stands for the patch of paper between it and its neighbours,
    one stamp spacing along the stroke and one sample spacing across the tip,
    and is splatted as `deposit` lays ink, so a pixel the tip sweeps whole reads
    1, one it grazes a share, and one it never reaches 0. It reads the positions
    of the samples that lay ink (`live`), not their weights, so every pixel it
    covers is one the stroke inks; the stroke's very start, where the pressure
    is still zero, lays none and covers nothing. It counts only the set-down: the
    stamps no further along the path than the box reaches from the start, plus
    the tip's widest offset. Those are all the stamps that can reach the box on
    a path that does not turn back on itself, and a stroke that comes back over
    its own start later does not add to the cover.

    Args:
        lay: The stroke as laid out.
        pos: Where each sample lands, in the accumulator's pixels.
        live: Which samples lay ink, the samples' shape.
        box: The window `(y0, y1, x0, x1)`, in the accumulator's pixels.

    Returns:
        The cover, the window's shape.
    """
    y0, y1, x0, x1 = box
    sx, sy = float(lay.tr.x[0]), float(lay.tr.y[0])
    # Slicing first is what keeps the cover cheap on a long stroke: the mask and
    # the splat then read the set-down's samples alone.
    reach = math.hypot(max(sx - x0 + 1, x1 - sx), max(sy - y0 + 1, y1 - sy))
    n = int(np.searchsorted(lay.tr.t, reach + float(np.abs(lay.off).max()), side="right"))
    px, py = pos[0][:n].astype(np.float64), pos[1][:n].astype(np.float64)
    along = lay.tr.total / max(len(lay.tr.t) - 1, 1)
    across = lay.ink.width[:n] / max(lay.smp.m_hi - 1, 1)
    near = live[:n] & (px > x0 - 1) & (px < x1) & (py > y0 - 1) & (py < y1)
    # The bilinear splat of `deposit`, on the box with a pixel's margin all round,
    # so that every corner of a sample the mask keeps lands on it and none is
    # dropped or clipped: one `bincount` then lays all four corners at once.
    qx, qy, g = px[near] - (x0 - 1), py[near] - (y0 - 1), (along * across)[near.nonzero()[0]]
    fx, fy = np.floor(qx), np.floor(qy)
    ax, ay = qx - fx, qy - fy
    wide = x1 - x0 + 2
    at = fy.astype(np.intp) * wide + fx.astype(np.intp)
    corners = np.concatenate((at, at + 1, at + wide, at + wide + 1))
    shares = np.concatenate(
        (g * (1 - ax) * (1 - ay), g * ax * (1 - ay), g * (1 - ax) * ay, g * ax * ay)
    )
    cover = np.bincount(corners, shares, minlength=(y1 - y0 + 2) * wide).reshape(-1, wide)
    return np.minimum(cover[1:-1, 1:-1], 1.0).astype(F32)
