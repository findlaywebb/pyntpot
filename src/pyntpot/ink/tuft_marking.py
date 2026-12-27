"""A stroke of a soft brush marked on paper: the ink and the water it leaves.

Key functions: `brush_mark`, one stroke; `lay_strokes`, many strokes laid into one density.

The hand goes along the stroke (`pyntpot.ink.tuft_path`), its hairs are dealt their ink
(`pyntpot.ink.tuft_hairs`), and they are set down (`pyntpot.ink.tuft_setting`) on the paper
(`pyntpot.ink.tuft_ground`). Only the part of the sheet a stroke touches is worked. Strokes that are
short and thin are worked many at a time, which is several times as fast; a wide one goes alone.

The water it reports is what the brush put down, and nothing here moves it: a wet solver may be
handed the mark, and a mark that is not handed on is dry as it was laid.

Invariants: a stroke's mark depends on its seed and its own points and not on the strokes laid with
it, save that one repeating another exactly is told apart by its count; strokes are laid in the order
given; the density handed in is not changed.
"""

import math
from collections import Counter
from collections.abc import Iterator, Sequence
from dataclasses import dataclass, replace

import numpy as np
import numpy.typing as npt

from pyntpot.ink.checks import checked
from pyntpot.ink.keyed import keyed_rng, line_key
from pyntpot.ink.noise import F32, blur, smoothstep
from pyntpot.ink.sheet import Sheet
from pyntpot.ink.tuft import BrushMark, BrushStroke
from pyntpot.ink.tuft_ground import Ground, MarkedPart, soaks
from pyntpot.ink.tuft_hairs import Hairs
from pyntpot.ink.tuft_path import hand_path
from pyntpot.ink.tuft_setting import set_down

#: A stroke is named for its generator by its points rounded to this many full-size pixels: an
#: odd size, so that a point given to a tenth or a hundredth lies on no rounding edge.
_KEY_GRID_PX = 0.37
#: How many cells of the fine grid a render pixel has, by the least scale each is for. A proof has
#: more, so that a line thinner than its pixels is not made as thick as one.
_FINE = ((0.8, 2), (0.4, 3), (0.0, 4))
#: The steps along a stroke and the gap between hairs, at most, in cells of the fine grid; and how
#: much longer than the way from point to point a stroke is taken to be.
_STEP, _HAIR_GAP, _ROUND = 1.2, 1.18, 1.05
#: Steps come in eights and hairs in threes, so that strokes nearly alike are worked together.
_STEPS_IN, _HAIRS_IN = 8, 3
#: How many more hairs a brush on its side is drawn with: they lie along the trail, which is longer.
_LEANING_HAIRS = 1.8
#: The least a line is thinned to on a proof, as a share of its half width.
_LEAST_HALF = 0.3
#: How many cells of the fine grid are worked at a time, when strokes share it: what a
#: processor holds near it. And how many cells of marks are held before they are laid.
_TOGETHER, _HELD = 1 << 18, 1 << 23
#: The rank of `(place, value)` pairs.
_PAIRS = 2
#: The least weight a tone is read from.
_LEAST = 1e-4


@dataclass(frozen=True, eq=False)
class _Job:
    """One stroke waiting to be marked.

    Attributes:
        stroke: The stroke.
        points: Its points in full-size pixels, none the same as the one before it.
        rng: Its generator.
        steps: How many samples it has.
        hairs: How many hairs.
        cells: About how many cells of the fine grid it needs.
        alone: Whether it is worked by itself.
    """

    stroke: BrushStroke
    points: np.ndarray
    rng: np.random.Generator
    steps: int
    hairs: int
    cells: float
    alone: bool


def brush_mark(stroke: BrushStroke, sheet: Sheet, *, height: np.ndarray | None = None) -> BrushMark:
    """What one stroke of a soft brush leaves on a sheet.

    Source: `bristle-brush` in docs/explanation/references.md.

    Args:
        stroke: The stroke, its points in render pixels.
        sheet: The paper, whose tooth a dry stroke breaks on and whose scale the brush is drawn at.
        height: Another paper's height, `(h, w)`, spread evenly over 0 to 1, for a stroke on a
            paper that is not the sheet's own.

    Returns:
        The ink and the water, over the part of the sheet the stroke touches.

    Raises:
        ValueError: When `height` is not the sheet's shape or not in 0 to 1.
    """
    job = _job(stroke, sheet, keyed_rng(stroke.seed, *_key(stroke, sheet), 0))
    mark = _marked([job], sheet, _tooth(sheet, height))[0]
    water = mark.cover * F32(0.2 + 0.8 * stroke.dip.wet)
    return BrushMark(box=mark.box, ink=mark.ink, water=water)


def lay_strokes(
    dens: np.ndarray,
    strokes: Sequence[BrushStroke],
    sheet: Sheet,
    *,
    height: np.ndarray | None = None,
    run_px: float = 0.0,
) -> np.ndarray:
    """Strokes of a soft brush laid over what is already painted in the same ink.

    Args:
        dens: The density they are laid on, `(h, w)`: zeros for bare paper.
        strokes: The strokes, their points in render pixels, in the order they are laid.
        sheet: The paper.
        height: Another paper's height, as `brush_mark` takes it.
        run_px: 0 leaves each stroke dry before the next, so that they darken where they cross.
            Over 0 they are laid wet into one another: they join over gaps narrower than this, in
            full-size pixels, and their tones run together about as far.

    Returns:
        A new density, in 0 to 1.

    Raises:
        ValueError: When `dens` or `height` is not the sheet's shape, `height` is not in 0 to
            1, or `run_px` is under 0 or not finite.
    """
    checked("dens", dens, (sheet.h, sheet.w))
    checked("run_px", run_px)
    tooth = _tooth(sheet, height)
    out = np.array(dens, F32)
    wet = _Wet(out.shape) if run_px else None
    for jobs in _windows(strokes, sheet):
        for mark in _marked(jobs, sheet, tooth):
            x0, y0, x1, y1 = mark.box
            if wet:
                wet.add(mark)
            else:
                out[y0:y1, x0:x1] = 1 - (1 - out[y0:y1, x0:x1]) * (1 - mark.ink)
    return 1 - (1 - out) * (1 - wet.dried(run_px * sheet.scale)) if wet else out


class _Wet:
    """Strokes that are wet together: how much of the paper they cover, and their ink."""

    def __init__(self, shape: tuple[int, int]) -> None:
        """A sheet with nothing on it."""
        self._bare = np.ones(shape, F32)
        self._ink, self._cover = np.zeros(shape, F32), np.zeros(shape, F32)

    def add(self, mark: MarkedPart) -> None:
        """One more stroke."""
        x0, y0, x1, y1 = mark.box
        part = slice(y0, y1), slice(x0, x1)
        self._bare[part] *= 1 - mark.cover
        self._ink[part] += mark.ink
        self._cover[part] += mark.cover

    def dried(self, run: float) -> np.ndarray:
        """One density: the union of the strokes, their gaps closed, in the mean of their tones."""
        cover = 1 - self._bare
        closed = smoothstep(blur(cover, run / 2) - 0.5, 0.4)
        tone = blur(self._ink, run) / np.maximum(blur(self._cover, run), _LEAST)
        return np.minimum(tone, 1) * np.maximum(cover, closed)


def _key(stroke: BrushStroke, sheet: Sheet) -> tuple[int, int]:
    """The words that name a stroke, the same on a proof as on the print."""
    return line_key(np.asarray(stroke.points, np.float64) / sheet.scale, _KEY_GRID_PX)


def _tooth(sheet: Sheet, height: np.ndarray | None) -> np.ndarray:
    """The paper's height that the hairs are held against."""
    if height is None:
        return sheet._ranked_tooth()
    if (checked("height", height, (sheet.h, sheet.w)) > 1).any():
        raise ValueError("height has a value over 1")
    return height.astype(F32, copy=False)


def _windows(strokes: Sequence[BrushStroke], sheet: Sheet) -> Iterator[list[_Job]]:
    """The strokes in the order they are laid, as many at a time as it is well to hold."""
    seen: Counter[tuple[int, ...]] = Counter()
    waiting: list[_Job] = []
    held = 0.0
    for stroke in strokes:
        key = (stroke.seed, *_key(stroke, sheet))
        job = _job(stroke, sheet, keyed_rng(*key, seen[key]))
        seen[key] += 1
        waiting.append(job)
        held += job.cells
        if held > _HELD:
            yield [*waiting]
            waiting.clear()
            held = 0.0
    if len(waiting) > 0:
        yield waiting


def _job(stroke: BrushStroke, sheet: Sheet, rng: np.random.Generator) -> _Job:
    """How one stroke is to be worked."""
    grid = _grid(sheet) * sheet.scale
    points = np.asarray(stroke.points, np.float64) / sheet.scale
    way = np.diff(points, axis=0)
    points = points[np.concatenate([[True], way.any(axis=1)])]
    length = float(np.hypot(way[:, 0], way[:, 1]).sum())
    steps = math.ceil(_ROUND * length * grid / _STEP / _STEPS_IN) * _STEPS_IN + 1
    width = stroke.tuft.width_px
    spread = 1 + _LEANING_HAIRS * _most(stroke.lean)
    hairs = max(math.ceil(int(spread * width * grid / _HAIR_GAP) / _HAIRS_IN), _HAIRS_IN)
    wide, tall = np.ptp(points, axis=0) + width * (1 + stroke.tuft.length)
    cells = float(wide * tall) * grid**2
    alone = soaks(stroke, grid) or cells > _TOGETHER
    return _Job(stroke, points, rng, steps, hairs * _HAIRS_IN, cells, alone)


def _most(given: npt.ArrayLike) -> float:
    """The furthest from 0 that one of a stroke's values is given as."""
    values = np.asarray(given, np.float64)
    return float(np.abs(values[:, 1] if values.ndim == _PAIRS else values).max())


def _grid(sheet: Sheet) -> int:
    """How many cells of the fine grid a render pixel has."""
    return next(cells for least, cells in _FINE if sheet.scale >= least)


def _marked(jobs: Sequence[_Job], sheet: Sheet, tooth: np.ndarray) -> list[MarkedPart]:
    """Each stroke marked on the part of the sheet it touches, in the order they are given."""
    alike: dict[tuple[int, ...], list[int]] = {}
    for one, job in enumerate(jobs):
        key = (one,) if job.alone else (job.steps, job.hairs, len(job.points))
        alike.setdefault(key, []).append(one)
    marks: dict[int, MarkedPart] = {}
    for group in alike.values():
        filled = np.cumsum([jobs[one].cells for one in group]) // _TOGETHER
        for nth in np.unique(filled):
            some = [one for one, at in zip(group, filled, strict=True) if at == nth]
            done = _marked_together([jobs[one] for one in some], sheet, tooth)
            marks.update(zip(some, done, strict=True))
    return [marks[one] for one in range(len(jobs))]


def _marked_together(jobs: Sequence[_Job], sheet: Sheet, tooth: np.ndarray) -> list[MarkedPart]:
    """Strokes with as many points, steps and hairs as one another, marked on one grid."""
    fine = _grid(sheet)
    strokes, rngs = [job.stroke for job in jobs], [job.rng for job in jobs]
    path = hand_path(strokes, np.stack([job.points for job in jobs]), jobs[0].steps, rngs)
    # A hair is a cell of the grid thick each side of its line, which on a proof is more of it.
    thicker = 1 / (sheet.scale * fine) - 1 / _FINE[0][1]
    path = replace(path, half=np.maximum(path.half - thicker, _LEAST_HALF * path.half))
    hairs = Hairs(strokes, path, jobs[0].hairs, rngs)
    ground = Ground.under(path, sheet, fine)
    set_down(ground, hairs, path, strokes)
    return ground.dried(strokes, sheet, tooth)
