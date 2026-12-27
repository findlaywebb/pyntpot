"""Ink let into paper through the outlines of a word: gained at the edge, uneven within.

Key type: `LaidWord`, a word's outlines where they lie on the page. Key function: `word_density`, the
ink one word lays, over the window it lies in.

The outlines are filled finer than the picture, blurred, and cut at a threshold a little outside the
outline, so a corner rounds and a letter is heavier than its drawing, as ink through a plate or
off a pen makes it; a weight thickens every stroke first. The same step strays the edge, swells a stroke and lets a hairline give out. The
ink's tone is then worked near full size: its rim, its hairlines, the dip, the plate's failing, and
for a pencil the grain of the paper and the direction of the stroke.

It does not set the letters, vary them (`letters.wander`) or colour the picture.

Invariants: outlines are in render pixels with y down; every length of an inking is multiplied by the
sheet's scale; what a word looks like depends on its place at full size and never on the window or
on what is beside it, so a proof lays the ink the print does; densities are `float32`, in 0 to 1.
"""

import math
from dataclasses import dataclass

import numpy as np

from pyntpot.ink.field_distances import edge_distance
from pyntpot.ink.noise import F32, blur
from pyntpot.ink.raster import fill_cov
from pyntpot.ink.sheet import Canvas, Sheet
from pyntpot.letters.inking import InkingStyle
from pyntpot.letters.placed_noise import noise_along, noise_grid

#: Type of this size or under is filled finer: the edge's blur is then two samples and not one.
_SMALL = 48.0
#: `blur` makes three box passes this many times its sigma wide each way.
_BLUR_REACH = 0.95
#: Small type gains more: by the spread, times this over the full-size type size.
_SMALL_GAIN = 14.0
#: The lean a downstroke is written at, in radians from the line.
_DOWNSTROKE = math.radians(68)
#: The spread of the paper's fine tooth, once its slow rise and fall is taken out.
_TOOTH = 0.1
#: The normal distribution, by how many sigmas past an edge a point lies.
_SIGMAS = np.linspace(-4.0, 4.0, 513)
_NORMAL = np.array([0.5 * (1 + math.erf(z / math.sqrt(2))) for z in _SIGMAS])


@dataclass(frozen=True, eq=False)
class LaidWord:
    """One word where it lies.

    Attributes:
        rings: Its contours, in render pixels with y down.
        size: The type size, in render pixels.
        start: Where the word starts on its line.
        turn: The angle of its line, in radians, with y down.
        dipped: How far the pen had written on its dip at the word's start, in type sizes.
    """

    rings: tuple[np.ndarray, ...]
    size: float
    start: tuple[float, float]
    turn: float
    dipped: float


@dataclass(frozen=True)
class _Window:
    """The part of the sheet a word lies in, and how finely it is worked.

    `tone` and `fill` are samples a render pixel, `fill` a multiple of `tone`.
    """

    left: int
    top: int
    w: int
    h: int
    scale: float
    tone: int
    fill: int

    def places(self, samples: int) -> tuple[np.ndarray, np.ndarray]:
        """Where the rows and the columns of a grid are, in full-size pixels."""
        rows = (np.arange(self.h * samples) + 0.5) / samples + self.top
        columns = (np.arange(self.w * samples) + 0.5) / samples + self.left
        return rows / self.scale, columns / self.scale


def word_density(
    word: LaidWord, sheet: Sheet, inking: InkingStyle, seed: int
) -> tuple[tuple[slice, slice], np.ndarray] | None:
    """The ink one word lays.

    Args:
        word: The word.
        sheet: The paper it is laid on.
        inking: What the ink does.
        seed: Which time.

    Returns:
        The rows and columns of the sheet the word lies in, and the ink laid on them, 0 to 1; None
        when it lies wholly off the sheet.
    """
    window = _window(word, sheet, inking)
    if window is None:
        return None
    laid = _edged(word, window, inking, seed)
    size = word.size / window.scale
    dens = laid * _tone(laid, size, window, inking, seed)
    if inking.upstroke_lift:
        dens *= 1 - inking.upstroke_lift * _upstroke(laid, size, window, word.turn)
    if inking.fade:
        dens *= _dip(word, window, inking, seed)
    at = (slice(window.top, window.top + window.h), slice(window.left, window.left + window.w))
    if inking.grain:
        dens = laid * _grained(dens, laid, size, window, (sheet.paper[at], inking.grain, seed))
    return at, np.clip(_block_mean(dens, window.tone) * F32(inking.strength), 0, 1)


def _window(word: LaidWord, sheet: Sheet, inking: InkingStyle) -> _Window | None:
    """The part of the sheet a word reaches, or None when it reaches none."""
    points = np.concatenate(word.rings)
    pad = 4 + word.size * (0.05 + inking.weight)
    left, top = np.maximum(np.floor(points.min(0) - pad), 0).astype(int)
    right, bottom = np.minimum(np.ceil(points.max(0) + pad), (sheet.w, sheet.h)).astype(int)
    if left >= right or top >= bottom:
        return None
    tone = max(round(1 / sheet.scale), 1)
    wanted = _blur_sigma(word.size / sheet.scale) / (inking.soft_px * sheet.scale)
    fill = tone * max(round(wanted / tone), 1)
    return _Window(
        int(left), int(top), int(right - left), int(bottom - top), sheet.scale, tone, fill
    )


def _blur_radius(size: float) -> int:
    """How many samples each way the edge's blur reaches a pass, by the full-size type size."""
    return 2 if size <= _SMALL else 1


def _blur_sigma(size: float) -> float:
    """What that blur's sigma comes to, in samples: three boxes `2r + 1` wide."""
    radius = _blur_radius(size)
    return math.sqrt(radius * (radius + 1))


def _edged(word: LaidWord, window: _Window, inking: InkingStyle, seed: int) -> np.ndarray:
    """The letters filled and their ink let out past the edge, on the tone grid."""
    fill, scale, size = window.fill, window.scale, word.size / window.scale
    height = window.h * fill
    corner = np.array([window.left, window.top])
    rings = [(ring - corner) * (fill, -fill) + (0, height) for ring in word.rings]
    filled = fill_cov(
        [ring.tolist() for ring in rings], Canvas.pixels(w=window.w * fill, h=height), 1
    )
    if inking.weight:
        filled = _thickened(filled, inking.weight * word.size * fill)
    gain = _gain(_block_mean(filled, fill // window.tone), size, window, inking, seed)
    sigma = _blur_sigma(size) / fill / scale
    cut = np.interp(-gain / sigma, _SIGMAS, _NORMAL).astype(F32)
    soft = blur(filled, _blur_radius(size) / _BLUR_REACH)
    widest = F32(max(0.3 if inking.grain else 0.18, 0.26 / _blur_radius(size)))
    # A cut near 0 or 1 takes a narrow ramp, so that bare paper stays bare and a stroke's middle solid.
    ramp = np.minimum(widest, 2 * np.minimum(cut, 1 - cut))
    return _block_mean(np.clip((soft - cut) / ramp + F32(0.5), 0, 1), fill // window.tone)


def _thickened(filled: np.ndarray, grown: float) -> np.ndarray:
    """Filled letters with so many samples put on each side of every stroke; an empty fill stays empty."""
    if not filled.any():
        return filled
    return np.clip(edge_distance(filled) + F32(grown + 0.5), 0, 1)


def _gain(
    letters: np.ndarray, size: float, window: _Window, inking: InkingStyle, seed: int
) -> np.ndarray:
    """How far past the outline the ink reaches at each place, in full-size pixels.

    `letters` is the filled letters on the tone grid; the gain is on the fill grid.
    """
    places = window.places(window.fill)
    gain = np.full((window.h * window.fill, window.w * window.fill), inking.spread_px, F32)
    gain *= 1 + _SMALL_GAIN / size
    if inking.rough_px:
        cell = max(0.035 * size, 1.4)
        stray = noise_grid(seed + 11, *places, cell) * F32(0.6)
        stray += noise_grid(seed + 12, *places, 3 * cell) * F32(0.6)
        gain += inking.rough_px * min(size / 60, 1.0) * stray
    large = min(max(size / 40 - 1, 0.0), 1.0)
    if large and (inking.swell or inking.breaks):
        broad = np.clip(_body(letters, size, window) / F32(0.75), 0, 1)
        broad = broad.repeat(window.fill // window.tone, 0)
        broad = broad.repeat(window.fill // window.tone, 1)
        gain += inking.swell * size * large * broad * noise_grid(seed + 13, *places, 0.45 * size)
        thin = noise_grid(seed + 14, *places, 0.3 * size) - F32(1 - inking.breaks)
        gain -= large * (0.016 * size + 0.6) * (1 - broad) * np.clip(thin * 5, 0, 1)
    return gain


def _body(laid: np.ndarray, size: float, window: _Window) -> np.ndarray:
    """How much ink there is about each place: near 1 well inside a broad stroke, little on a hairline."""
    return blur(laid, max(size * 0.03, 0.7) * window.scale * window.tone)


def _tone(
    laid: np.ndarray, size: float, window: _Window, inking: InkingStyle, seed: int
) -> np.ndarray:
    """How thick the ink lies within the letters, about 1."""
    places = window.places(window.tone)
    cell = max(size * 0.5, 6.0)
    slow = noise_grid(seed + 21, *places, cell) + noise_grid(seed + 22, *places, cell / 2) * F32(
        0.5
    )
    slow += _speckle(seed + 25, places) * F32(0.25)
    tone = 1 - inking.mottle * 2 * np.clip(F32(0.15) + slow * F32(0.55), 0, 1)
    body = _body(laid, size, window)
    broad = np.clip(body / F32(0.75), 0, 1)
    if inking.hairline_fade:
        tone *= 1 - inking.hairline_fade * min(size / 40, 1.0) * (1 - broad)
    large = min(max(size / 30 - 1, 0.0), 1.0)
    if inking.rim and large:
        edge = (1 - body) * np.clip((laid - F32(0.6)) * 3, 0, 1)
        tone *= 1 + inking.rim * (edge - F32(0.35) * np.clip(body * F32(1.6) - 1, 0, 1))
    if inking.starve and large:
        rows, columns = places
        # Fields much taller than wide: a plate's ink fails along a stem, not in spots.
        streak = noise_grid(seed + 23, rows, columns * 7, max(size * 0.35, 9.0))
        streak += noise_grid(seed + 24, rows, columns * 5, max(size * 0.12, 5.0)) * F32(0.7)
        edge = F32(0.3) + F32(0.7) * np.clip((1 - body) * 3, 0, 1)
        tone *= 1 - inking.starve * large * edge * np.clip(streak * F32(1.3) - F32(0.25), 0, 1)
    return tone


def _dip(word: LaidWord, window: _Window, inking: InkingStyle, seed: int) -> np.ndarray:
    """How much ink the pen still has, along the word."""
    rows, columns = window.places(1)
    along = (columns * window.scale - word.start[0]) * math.cos(word.turn)
    along = along[None] + ((rows * window.scale - word.start[1]) * math.sin(word.turn))[:, None]
    written = word.dipped + along / word.size
    spent = np.clip(written / inking.dip_em * 1.15 - 0.1, 0, 1) ** 1.4
    fresh = 0.1 * np.exp(-np.clip(written, 0, None) * 30 / inking.dip_em)
    pressed = 0.12 * noise_along(seed + 31, written, 4.0)
    held = (1 - inking.fade * spent + fresh + pressed).astype(F32)
    return held.repeat(window.tone, 0).repeat(window.tone, 1)


def _upstroke(laid: np.ndarray, size: float, window: _Window, turn: float) -> np.ndarray:
    """How far each place is on a stroke that runs up and not down, 0 to 1, by the ink's own lie."""
    unit = window.scale * window.tone
    down, across = np.gradient(blur(laid, 0.8 * unit))
    reach = max(size * 0.03, 1.2) * unit
    xx, yy, xy = (blur(a, reach) for a in (across * across, down * down, across * down))
    # The gradient lies across the stroke, so the stroke is a right angle from it.
    lie = math.pi / 2 - (0.5 * np.arctan2(2 * xy, xx - yy) - turn)
    return 1 - np.clip(np.cos(lie - _DOWNSTROKE) ** 2 * F32(1.5) - F32(0.3), 0, 1)


def _grained(
    dens: np.ndarray,
    laid: np.ndarray,
    size: float,
    window: _Window,
    ground: tuple[np.ndarray, float, int],
) -> np.ndarray:
    """Graphite left on the high places of the paper, and darker along one edge of a stroke.

    `ground` is the paper under the window, how far its tooth gates the graphite, and the seed.
    """
    paper, grain, seed = ground
    tooth = (paper - blur(paper, 4 * window.scale)) / F32(_TOOTH)
    tooth = tooth.repeat(window.tone, 0).repeat(window.tone, 1)
    places = window.places(window.tone)
    high = tooth * F32(0.3) + _speckle(seed + 41, places) * F32(0.6)
    high += noise_grid(seed + 42, *places, 1.7) * F32(0.35)
    near = max(size * 0.02, 0.8) * window.scale * window.tone
    down, across = np.gradient(blur(laid, near))
    side = np.clip((down * F32(0.8) + across * F32(0.6)) * F32(2.2 * near), -1, 1)
    pressed = min(max(0.25 + size / 110, 0.3), 1.0)
    held = dens * (F32(1.12) - F32(0.3) * side)
    return np.clip(held - grain * pressed * (F32(0.33) - F32(0.42) * high), 0, 1)


def _speckle(seed: int, places: tuple[np.ndarray, np.ndarray]) -> np.ndarray:
    """Noise with no two full-size pixels alike, in -1 to 1."""
    rows, columns = places
    return noise_grid(seed, rows - 0.5, columns - 0.5, 1.0)


def _block_mean(a: np.ndarray, n: int) -> np.ndarray:
    """An array with each `n` by `n` block brought down to its mean."""
    if n == 1:
        return a.astype(F32, copy=False)
    h, w = a.shape
    return a.reshape(h // n, n, w // n, n).mean((1, 3), dtype=F32)
