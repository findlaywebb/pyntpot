"""What the plates of history share beyond `data_by_hand_kit`: a dry sheet, a copper plate's mark, and a colourist's brush.

`dry_plate` is a `Plate` whose washes dry with a crisp edge. `plate_mark` is what the press leaves round an
engraving: a step in the paper, and the film of ink that wiping left inside it. `brushed` washes a shape as someone who tints
by the dozen does: over the line here and short of it there, one end wetter than the other. `brush_line`
is one pull of a small loaded brush, with a hard edge where it dried. `graver` is the engraver's tool as a pen,
`inked` draws many lines with it at once, and `runs_outside` cuts lines where something else stands.

It is a helper, not a picture.
"""

import copy
import dataclasses
import math
from collections.abc import Callable, Sequence

import numpy as np
from data_by_hand_kit import Plate, noise

from pyntpot.ink import (
    Canvas,
    Colour,
    PaperStyle,
    Pen,
    Sheet,
    WashOptions,
    filled,
    ink_lines,
    misfit,
    paper_plate,
    ramp,
    wash,
)

#: How a tint dries: a crisp edge, darker there, and the paper's tooth showing through it.
TINTED = WashOptions(wobble=2.0, dry=1.4, rim_px=4.5, gran=0.30, uneven=0.30, tooth=0.40)
#: The same from a small brush, for a line of colour.
LINED = WashOptions(wobble=1.2, dry=1.1, rim_px=2.4, gran=0.30, uneven=0.40, tooth=0.46)
#: A sheet's noise fields, which a window of it takes its part of.
_FIELDS = ("paper", "coarse", "fine", "wet", "gran")
#: The room left round what is washed in a window, in full-size pixels.
_ROOM = 30.0
#: The fewest points a stroke is worth drawing with.
_FEWEST = 2


def dry_plate(w: int, h: int, *, scale: float, seed: int, tint: str) -> Plate:
    """Clean, dry paper, `w` by `h` full-size pixels, painted at a scale."""
    style = PaperStyle(
        paper_hex=Colour(tint),
        paper_tooth=0.05,
        paper_worn=0.0,
        paper_vignette=0.0,
        paper_foxing=0.0,
    )
    sheet = Sheet(
        w=round(w * scale),
        h=round(h * scale),
        gran_px=3.0,
        seed=seed,
        fibre=0.3,
        scale=scale,
        damp=0.2,
    )
    paper = paper_plate(sheet, Canvas.pixels(w=sheet.w, h=sheet.h), style)
    return Plate(sheet, style, paper, paper)


def graver(width_px: float) -> Pen:
    """A burin: a clean line that swells where it is pushed deep and comes out of the copper to a point."""
    return Pen(
        width_px=width_px,
        vary=0.28,
        lift_px=70.0,
        lift_to=0.2,
        ink=0.94,
        skip=0.05,
        ragged_px=0.3,
    )


def plate_mark(plate: Plate, box: tuple[float, float, float, float], *, seed: int) -> Plate:
    """The plate with the dent of the copper round it, `box` in full-size pixels, and the tone of a wiped plate in it."""
    k, (h, w) = plate.sheet.scale, plate.shape
    y, x = np.mgrid[0:h, 0:w].astype(np.float32) / k
    left, top, right, foot = box
    middle, half = ((left + right) / 2, (top + foot) / 2), ((right - left) / 2, (foot - top) / 2)
    corner = 16.0
    qx = np.abs(x - middle[0]) - half[0] + corner
    qy = np.abs(y - middle[1]) - half[1] + corner
    away = np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0)
    away += 1.7 * (noise((h, w), (700 * k, 700 * k), seed) - 0.5) - corner
    lit = np.where((x - middle[0]) / half[0] + (y - middle[1]) / half[1] > 0, 1.0, -1.0)
    step = 0.055 * lit * np.exp(-(((away - 1.5) / 3.2) ** 2))
    dent = 0.5 + noise((h, w), (40 * k, 40 * k), seed + 1)
    step -= 0.075 * np.exp(-(((away + 2.0) / 1.7) ** 2)) * dent + 0.012 * np.exp(-np.abs(away) / 26)
    wiped = 0.5 * noise((h, w), (16 * k, 420 * k), seed + 2)
    wiped += 0.5 * noise((h, w), (330 * k, 520 * k), seed + 3)
    film = ramp(-away, 0, 7) * (0.012 + 0.034 * wiped + 0.035 * np.exp(np.minimum(away, 0) / 34))
    image = np.clip(plate.image * (1 + step - film)[..., None], 0, 1).astype(np.float32)
    return dataclasses.replace(plate, image=image)


def windowed(
    plate: Plate, ring: np.ndarray, lay: Callable[[Plate, np.ndarray], np.ndarray]
) -> np.ndarray:
    """What `lay` makes of a plate and an outline, worked over the outline's own window and put back in a sheet of 0."""
    k, (h, w) = plate.sheet.scale, plate.shape
    low = np.floor((ring.min(0) - _ROOM) * k).astype(int)
    high = np.ceil((ring.max(0) + _ROOM) * k).astype(int)
    (left, top), (right, foot) = np.maximum(low, 0), np.minimum(high, (w, h))
    part = copy.copy(plate.sheet)
    for name in _FIELDS:
        setattr(part, name, getattr(plate.sheet, name)[top:foot, left:right])
    part.h, part.w = part.paper.shape
    out = np.zeros((h, w), np.float32)
    out[top:foot, left:right] = lay(
        dataclasses.replace(plate, sheet=part), ring - np.array([left, top]) / k
    )
    return out


def inked(
    plate: Plate, groups: Sequence[tuple[Sequence[np.ndarray], float]], pen: Pen, *, seed: int
) -> np.ndarray:
    """Lines as one density, drawn in one call over their own window: groups of them, each so many times the pen's width."""
    lines = [np.asarray(line, float) for some, _ in groups for line in some]
    widths = [np.full(2, times) for some, times in groups for _ in some]
    if not lines:
        return np.zeros(plate.shape, np.float32)
    ends = np.cumsum([len(line) for line in lines])[:-1]

    def lay(part: Plate, points: np.ndarray) -> np.ndarray:
        return ink_lines(
            part.scaled(np.split(points, ends)), pen, part.sheet, seed=seed, widths=widths
        )

    return windowed(plate, np.concatenate(lines), lay)


def brushed(
    plate: Plate, ring: np.ndarray, *, body: float = 0.3, miss: float = 4.0, seed: int = 0
) -> np.ndarray:
    """A shape tinted by hand: a density, thin in one place and pooled in another, with a tide mark or two."""

    def lay(part: Plate, outline: np.ndarray) -> np.ndarray:
        k, (h, w) = part.sheet.scale, part.shape
        cover = filled([outline * k], w=w, h=h)
        loose = misfit(cover, miss_px=miss, scale=k, seed=seed)
        pooled = 0.62 + 0.76 * noise((h, w), (260 * k, 330 * k), seed + 1)
        pooled *= 0.84 + 0.32 * noise((h, w), (40 * k, 90 * k), seed + 2)
        pooled *= 1 + 0.30 * _tides((h, w), k, seed + 3)
        return wash(loose, part.sheet, body=body * pooled, pool=body * 0.8, options=TINTED)

    return np.clip(windowed(plate, np.asarray(ring, float), lay), 0, 1)


def _tides(shape: tuple[int, int], k: float, seed: int) -> np.ndarray:
    """Where a wash was left to dry at one side before the next stroke met it: a thin dark line, soft on one side."""
    lie = noise(shape, (190 * k, 420 * k), seed) + 0.10 * noise(shape, (22 * k, 30 * k), seed + 1)
    slope = np.hypot(*np.gradient(lie)) + 1e-5
    off = (lie - 0.56) / slope / k
    here = ramp(noise(shape, (160 * k, 260 * k), seed + 2), 0.55, 0.75)
    return here * np.exp(-np.maximum(off / 7, -off / 1.2))


def brush_line(
    plate: Plate, line: np.ndarray, width: float, *, body: float = 0.6, seed: int = 0
) -> np.ndarray:
    """A line of colour from a loaded brush: a density with a hard, darker edge, that fattens and starves."""
    rng = np.random.default_rng(seed)
    path = even(np.asarray(line, float), 3.0)
    n = len(path)
    way = np.gradient(path, axis=0)
    way /= np.maximum(np.hypot(*way.T)[:, None], 1e-6)
    across = np.stack([-way[:, 1], way[:, 0]], 1)
    fat = width * (0.5 + 0.17 * slow(rng, n, 22) + 0.13 * slow(rng, n, 5))
    fat *= np.minimum(1, 0.55 + np.minimum(np.arange(n), np.arange(n)[::-1]) / 5)
    fat = np.maximum(fat, 0.55 / plate.sheet.scale)
    off = 0.30 * width * slow(rng, n, 60) + 0.12 * width * slow(rng, n, 9)
    sides = [path + across * (off + fat)[:, None], (path + across * (off - fat)[:, None])[::-1]]

    def lay(part: Plate, outline: np.ndarray) -> np.ndarray:
        k, (h, w) = part.sheet.scale, part.shape
        load = 0.7 + 0.6 * noise((h, w), (60 * k, 90 * k), seed + 1)
        cover = filled([outline * k], w=w, h=h)
        return wash(cover, part.sheet, body=body * load, pool=body * 0.7, options=LINED)

    return np.clip(windowed(plate, np.concatenate(sides), lay), 0, 1)


def even(line: np.ndarray, step: float) -> np.ndarray:
    """A line with a point about every `step` pixels."""
    run = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(line, axis=0).T))])
    # A line may be a whole number of steps long but for a last bit, which is not the same on every machine.
    at = np.linspace(0, run[-1], max(math.ceil(run[-1] / step - 1e-6), 8))
    return np.stack([np.interp(at, run, line[:, a]) for a in (0, 1)], 1)


def slow(rng: np.random.Generator, n: int, cell: float) -> np.ndarray:
    """A slow wander along `n` points, about -1 to 1."""
    knots = rng.normal(0, 0.6, int(n / cell) + 4)
    at = np.arange(n) / cell
    i = at.astype(int)
    f = at - i
    f = f * f * (3 - 2 * f)
    return knots[i] * (1 - f) + knots[i + 1] * f


def runs_outside(
    line: Sequence[tuple[float, float]] | np.ndarray,
    blocked: Callable[[np.ndarray, np.ndarray], np.ndarray],
    *,
    step: float = 2.0,
) -> list[np.ndarray]:
    """The parts of a line where `blocked`, asked of its x and y, says nothing stands."""
    fine = even(np.asarray(line, float), step)
    free = ~blocked(fine[:, 0], fine[:, 1])
    edges = np.flatnonzero(np.diff(free.astype(int))) + 1
    pieces = np.split(np.arange(len(fine)), edges)
    return [fine[p] for p in pieces if free[p[0]] and len(p) >= _FEWEST]
