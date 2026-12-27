"""Tints: a tone as an old print makes it, out of grain, dots or lines.

Key names: `tint`, and `TintKind`, the four ways it has: `"crayon"`, the grain of a lithographer's
crayon on a stone; `"stipple"`, an engraver's dots; `"ruled"`, his parallel lines; `"mezzotint"`,
the velvet of a rocked plate.

It gives a density and chooses no colour. It keeps to the tone it is given, edge and all: a
colourist's edge is `pyntpot.ink.hand_colouring`'s.

Invariants: a tint lays nothing where the tone is 0, save that a rule or a dot may reach a pixel or
two past it; a darker tone is a darker tint; it is a pure function of its arguments.
On a proof the dots and rules lie where they will, and a crayon's or a mezzotint's grain does not: it is
as dark, and as smooth as the full-size grain brought down.
"""

import math
from dataclasses import replace
from typing import Literal, assert_never

import numpy as np

from pyntpot.ink.checks import checked
from pyntpot.ink.drawn_lines import ruled
from pyntpot.ink.grain import full_size, grain, rank, resized
from pyntpot.ink.keyed import keyed_rng
from pyntpot.ink.noise import F32, blur, value_noise
from pyntpot.ink.pen import Pen
from pyntpot.ink.pen_inking import pen_density
from pyntpot.ink.sheet import Sheet
from pyntpot.ink.stippling import stipple

TintKind = Literal["crayon", "stipple", "ruled", "mezzotint"]
"""How a tint is made: `"crayon"` grain, `"stipple"` dots, `"ruled"` lines or a `"mezzotint"` ground."""

#: The size of each kind's grain when none is asked for, in pixels.
_GRAIN_PX: dict[TintKind, float] = {"crayon": 1.1, "stipple": 2.6, "ruled": 4.0, "mezzotint": 1.4}
#: The clouds a crayon's grain lies in: how far across they are, and how deep.
_CLOUDS = ((40.0, 0.26), (16.0, 0.14))
#: How much more a crayon lays where it starts than halfway, and how much less where it ends.
_TIRES = 0.2
#: The share of a tone that is even, under a crayon's grain and between a mezzotint's lights.
_EVEN = {"crayon": 0.24, "mezzotint": 0.45}
#: The tone at which a grain's dots are neither sparse nor crowded, and the power that shapes them.
_MIDDLE, _SHAPE = 0.45, 1.3
#: The ways a mezzotint's plate is rocked, in radians, and how long each cut is.
_ROCKED, _CUT_PX = (0.35, 1.25, 2.1, 2.8), 11
#: A mezzotint's palest tones are scraped clean: this many times the tone is its share of the ground.
_SCRAPED = 8.0
#: A stipple's dot in its pitch, at the palest and at the darkest, where dots merge, and the power
#: that keeps them small until the tone is dark.
_DOTS, _DOTS_GROW = (0.5, 2.3), 2.0
#: The dots in a square of the pitch at a tone of 1.
_CROWDED = 0.68
#: How far about a dot its size is read from, in pitches: about as far as the widest dot spreads. Under
#: the least, in pixels, a pixel is that large itself, and is read alone.
_READ_ABOUT, _LEAST_ABOUT = 0.6, 0.7
#: The least share of what is about a dot that is taken to be inside the tone: a square corner's.
_CORNER = 0.25
#: A rule's width in its spacing at a tone of 1, where the rules close up, and the least tone it is drawn for.
_RULE, _PALEST = 1.05, 0.02
#: How far a rule takes to thin away at each end, in spacings, and the share of its width it ends at.
_TAPER, _POINT = 2.5, 0.08
#: The most of its length that is, at each end, and the least, in its widths: less, and its round end
#: would lie outside the tone.
_TAPER_SHARE, _ROUND = 0.2, 0.65
#: The power of what a rule loses to its thin ends that it is cut wider by.
_MADE_UP = 1 / 3
#: The fewest points a rule's widths are worked out at for each of its halves.
_FEWEST = 8
#: A tone fewer spacings across than this has its rules shared out evenly over it.
_FEW = 4
#: A tone has rows and columns.
_PLANE = 2


def tint(
    tone: np.ndarray,
    sheet: Sheet,
    *,
    kind: TintKind = "crayon",
    grain_px: float | None = None,
    angle: float = 0.5,
    seed: int = 0,
) -> np.ndarray:
    """A tone as a density made of grain, dots or lines.

    A crayon's grain is of two sizes, dots of about a pixel in soft clouds, and it thins as the hand
    tires, along `angle` from one side of the tone to the other: tint one shape a call, and
    each has its own.

    A stipple's dots lie as thick as the tone is dark at each pixel, and each is as large as the tone is
    dark about it, over the size of the widest dot, not counting where the tone is 0. So one dark pixel makes
    no large dot, and a dot by an edge is no smaller than one in the middle.

    Rules lay eight to nine tenths of the tone, whatever the size of the shape, from three pixels across.
    A bar one or two pixels across is paler, and how much depends on where it falls: it can have as little
    as 0.36 of the tone. Each rule thins away at both ends over 2.5 spacings, or over a fifth of its own
    length if that is less.

    Args:
        tone: How dark each pixel is, `(h, w)` in 0 to 1: a coverage mask times a strength.
        sheet: The paper; its `scale` is what `grain_px` is multiplied by.
        kind: What the tint is made of.
        grain_px: The size of the crayon's grain or the mezzotint's burr, the pitch of the stipple at
            its darkest, or the spacing of the rules. None is 1.1, 1.4, 2.6 or 4.
        angle: The way the rules run, or the way the crayon works across the tone, in radians from
            the page's horizontal with y down. The other two do not read it.
        seed: The seed.

    Returns:
        Density in 0 to 1, the size of the sheet.

    Raises:
        ValueError: When the tone is not the sheet's shape, is outside 0 to 1 or is not finite, when
            `grain_px` is not over 0, or when there is no such `kind`.
    """
    if kind not in _GRAIN_PX:
        raise ValueError(f"kind is one of {', '.join(_GRAIN_PX)}, got {kind!r}")
    checked("tone", tone, (sheet.h, sheet.w))
    if tone.ndim != _PLANE or tone.max(initial=0.0) > 1:
        raise ValueError("a tone is (h, w), from 0 to 1")
    size = _GRAIN_PX[kind] if grain_px is None else grain_px
    if not 0 < size < math.inf:
        raise ValueError(f"grain_px is {grain_px}, and has to be over 0")
    out = np.zeros(tone.shape, F32)
    rows, columns = (np.flatnonzero((tone > 0).any(axis=axis)) for axis in (1, 0))
    if not len(rows):
        return out
    box = (slice(rows[0], rows[-1] + 1), slice(columns[0], columns[-1] + 1))
    inside = tone[box].astype(F32)
    rng = keyed_rng(seed, "tint", kind)
    match kind:
        case "crayon" | "mezzotint":
            out[box] = _grained(inside, kind, (size, angle), sheet.scale, rng)
        case "stipple":
            out = _stippled(inside, (columns[0], rows[0]), size, sheet, seed)
        case "ruled":
            out = _ruled(tone, size, angle, sheet, rng)
        case _:
            assert_never(kind)
    return out


def _grained(
    tone: np.ndarray,
    kind: Literal["crayon", "mezzotint"],
    how: tuple[float, float],
    scale: float,
    rng: np.random.Generator,
) -> np.ndarray:
    """A crayon or a mezzotint, by the size of its grain and the way it is worked.

    A proof's grain is the full-size grain averaged, so it is laid at full size. Brought down, it would run
    a pixel past a curved edge, and is cut to the tone.
    """
    (size, angle), large, shape = how, max(scale, 1.0), tone.shape
    asked = resized(tone, full_size(shape, scale)) if scale < 1 else tone
    if kind == "crayon":
        laid = _crayon(asked, size, angle, large, rng)
    else:
        laid = _mezzotint(asked, size * large, large, rng)
    return laid if laid.shape == shape else resized(laid, shape) * (tone > 0)


def across(cover: np.ndarray, angle: float) -> np.ndarray:
    """How far along an angle each pixel is, from -1 at one side of what is covered to 1 at the other."""
    y, x = np.indices(cover.shape, F32)
    along = x * F32(math.cos(angle)) + y * F32(math.sin(angle))
    held = along[cover > 0]
    if not len(held):
        return np.zeros_like(along)
    low, high = float(held.min()), float(held.max())
    return np.clip((along - (low + high) / 2) / max((high - low) / 2, 1.0), -1, 1)


def _specks(field: np.ndarray, tone: np.ndarray, even: float) -> np.ndarray:
    """Specks whose mean is 1 at every tone: few and strong where it is pale, many where it is dark."""
    power = _SHAPE * np.sqrt(_MIDDLE / np.maximum(tone, F32(0.02)))
    return even + (1 - even) * (power + 1) * rank(field) ** power


def _crayon(
    tone: np.ndarray, size: float, angle: float, scale: float, rng: np.random.Generator
) -> np.ndarray:
    """A lithographer's crayon: specks, in clouds, thinning along the angle."""
    h, w = tone.shape
    laid = tone * (1 - F32(_TIRES) * across(tone, angle))
    for cell, deep in _CLOUDS:
        laid *= 1 + F32(deep) * (2 * value_noise(h, w, cell * scale, rng) - 1)
    specks = _specks(grain((h, w), size * scale, rng), laid, _EVEN["crayon"])
    return np.clip(laid * specks, 0, 1)


def _mezzotint(tone: np.ndarray, size: float, scale: float, rng: np.random.Generator) -> np.ndarray:
    """A plate rocked all over and scraped back: light specks in the dark, crossed four ways."""
    burr = np.zeros(tone.shape, F32)
    long = round(_CUT_PX * scale / 2)
    for way in _ROCKED:
        cut = grain(tone.shape, size, rng)
        shifts = [
            (round(k * math.sin(way)), round(k * math.cos(way))) for k in range(-long, long + 1)
        ]
        drawn = np.sum([np.roll(cut, shift, (0, 1)) for shift in shifts], axis=0)
        drawn -= blur(drawn, 4 * scale)
        burr += drawn / max(float(drawn.std()), 1e-6)
    burr += grain(tone.shape, size, rng)
    burr /= max(float(burr.std()), 1e-6)
    lights = (1 - tone) * _specks(burr, 1 - tone, _EVEN["mezzotint"])
    return np.clip(1 - lights, 0, 1) * np.minimum(_SCRAPED * tone, 1)


def _stippled(
    tone: np.ndarray, corner: tuple[int, int], pitch: float, sheet: Sheet, seed: int
) -> np.ndarray:
    """An engraver's stipple: more dots where it is darker, and larger ones.

    Where a dot lies is asked of the tone at that pixel, and how large it is of the tone about it: read at
    one pixel, a dark speck under a dot would make it several times the size of those beside it.
    """
    about = _tone_about(tone, _READ_ABOUT * pitch * sheet.scale)
    # Dots that grow as they gather would darken too slowly at first and then too fast. Ask for the
    # tone whose dots cover what this one should, allowing for those that lie over each other.
    asked = np.linspace(0, 1, 65)
    covers = 1 - np.exp(-_CROWDED * asked * math.pi / 4 * _dot_width(asked) ** 2)
    tone, about = (np.interp(t, covers / covers[-1], asked).astype(F32) for t in (tone, about))
    dots = stipple(tone, spacing_px=(pitch * sheet.scale, 6 * pitch * sheet.scale), seed=seed)
    if not dots:
        return np.zeros((sheet.h, sheet.w), F32)
    places = np.concatenate(dots).astype(np.intp)
    wide = _dot_width(about[places[:, 1], places[:, 0]])
    pen = Pen(width_px=pitch, vary=0.3, ink=0.95, ragged_px=0.4)
    widths = [np.array([w, w]) for w in wide]
    return pen_density([dot + corner for dot in dots], pen, sheet, seed=seed, widths=widths)


def _tone_about(tone: np.ndarray, reach: float) -> np.ndarray:
    """The tone averaged over a reach in pixels, not counting the bare paper past its edge."""
    if reach < _LEAST_ABOUT:
        return tone
    margin = math.ceil(3 * reach) + 1
    padded = np.pad(tone, margin)
    share = np.maximum(blur((padded > 0).astype(F32), reach), _CORNER)
    return (blur(padded, reach) / share)[margin:-margin, margin:-margin]


def _dot_width(tone: np.ndarray) -> np.ndarray:
    """How wide a stipple's dots are at each tone, in pitches."""
    least, most = _DOTS
    return least + (most - least) * tone**_DOTS_GROW


def _ruled(
    tone: np.ndarray, spacing: float, angle: float, sheet: Sheet, rng: np.random.Generator
) -> np.ndarray:
    """Parallel rules cut to the tone, each as wide at every point as the tone there asks."""
    h, w = tone.shape
    way = np.array([math.cos(angle), math.sin(angle)])
    down = np.array([-way[1], way[0]])
    middle = np.array([w, h]) / 2 / sheet.scale
    far = math.hypot(*middle)
    along = np.arange(-far, far)
    offsets, pitch = _set_out(tone, down, spacing, sheet.scale)
    lines, widths = [], []
    for offset in offsets:
        points = middle + np.outer(along, way) + (offset + rng.normal(0, 0.06) * pitch) * down
        dark = _read(tone, points * sheet.scale)
        ends = np.flatnonzero(np.diff(np.pad(dark > _PALEST, 1).astype(np.int8)))
        for start, stop in ends.reshape(-1, 2):
            lines.append(np.stack([points[start] - way / 2, points[stop - 1] + way / 2]))
            widths.append(_burin(_RULE * pitch * dark[start:stop], _TAPER * spacing) / spacing)
    # An engraver's plate is inked once: his lines do not run dry.
    pen = replace(Pen.ruling(spacing), blob=0.0, lift_to=1.0, speed=0.0, dip_px=0.0, ink=0.96)
    strokes = [run * sheet.scale for run in ruled(lines, over_px=1.0, slack_px=0.1)]
    return pen_density(strokes, pen, sheet, widths=widths)


def _set_out(
    tone: np.ndarray, down: np.ndarray, spacing: float, scale: float
) -> tuple[np.ndarray, float]:
    """Where each rule lies across the way they run, from the sheet's middle, and how far apart they are.

    A tone few spacings across is shared out evenly between as many rules as come nearest their
    spacing. Set where they fall, one more or one less would make it a different tone, or none.
    """
    h, w = tone.shape
    row, column = np.nonzero(tone > _PALEST)
    if not len(row):
        return np.zeros(0), spacing
    across = ((column + 0.5 - w / 2) * down[0] + (row + 0.5 - h / 2) * down[1]) / scale
    edge = (abs(down[0]) + abs(down[1])) / 2 / scale
    first, wide = across.min() - edge, np.ptp(across) + 2 * edge
    if wide < _FEW * spacing:
        count = max(round(wide / spacing), 1)
        return first + (np.arange(count) + 0.5) * wide / count, wide / count
    most = math.ceil(math.hypot(w, h) / 2 / scale / spacing)
    return np.arange(-most, most + 1) * spacing, spacing


def _burin(widths: np.ndarray, taper_px: float) -> np.ndarray:
    """A rule's widths, a pixel apart, thinning away at both ends as a burin goes in and comes out.

    A short rule thins over less of itself, but over no less than its round ends need to stay inside
    the tone; and it is cut the wider, to lay about what a long one does for its length. None is wider
    than it is long, or it would be a dot past a corner.
    """
    length = len(widths)
    # Two values a pixel and eight at least, so that the shape of a short rule is kept.
    at = np.linspace(0, length, 2 * max(length, _FEWEST) + 1)
    over = max(min(taper_px, _TAPER_SHARE * length), _ROUND * float(widths.max()))
    taper = np.clip(np.minimum(at, length - at) / min(over, length / 2), _POINT, 1) ** 0.7
    cut = np.interp(at - 0.5, np.arange(length), widths) * taper / taper.mean() ** _MADE_UP
    return np.minimum(cut, length)


def _read(tone: np.ndarray, points: np.ndarray) -> np.ndarray:
    """The tone at each point, and 0 off the sheet."""
    h, w = tone.shape
    column, row = np.floor(points).astype(np.intp).T
    on = (column >= 0) & (column < w) & (row >= 0) & (row < h)
    return np.where(on, tone[np.where(on, row, 0), np.where(on, column, 0)], 0)
