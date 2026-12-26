"""The ink pad: one class's strokes laid, saturated, gated on the paper and read back.

Key names: `InkPad`, one class's accumulator on the plate's grid or a finer one, with `lay` to
stamp strokes into it and `read` to get density back; `ink_density`, which turns an
accumulator into ink by saturating, gating on the paper and bleeding the edge; `_bleed`, the
mark's soft edge; `_reduce`, carrying a plane back down to the plate's grid.

It builds no brush and draws no bristle: strokes go through `pyntpot.ink.stamping`. It reads the
`BrushStyle` for the grid and the joining only.

Invariants: at a supersample of 1 the pad is the plate's own accumulator and every brush
is stamped unscaled; the density is clipped to 0 to 1; a stroke's bristles depend only on
the seed and the stroke (`ink.keyed`), never on the other strokes laid with it, save that
a stroke repeating an earlier one's key is told apart by its count.
"""

import numpy as np
from PIL import Image

from pyntpot.ink.brush import Brush, ink_aux, scaled_brush
from pyntpot.ink.brush_style import BrushStyle
from pyntpot.ink.chains import chain_lines
from pyntpot.ink.keyed import keyed_rng, line_key
from pyntpot.ink.noise import F32, blur
from pyntpot.ink.sheet import Sheet
from pyntpot.ink.stamping import stamp

#: Blur radius, in render pixels, at or under which a mark has no soft edge to wick.
_MIN_BLEED_PX = 0.4
#: A stroke is named for its generator by its points rounded to this many render pixels.
_KEY_GRID_PX = 1.0


#: How far round its ink a part of a plane is cut before it is reduced, in output pixels.
#: Lanczos weighs samples up to 3 output pixels from a pixel's centre, so ink reaches 4
#: pixels out. Those pixels need their own 4 as well: the filter scales its weights to what
#: is inside the image, so a window cut short weighs its samples differently.
_REDUCE_REACH_PX = 8


def ink_density(
    acc: np.ndarray,
    b: Brush,
    sheet: Sheet,
    aux: dict[str, np.ndarray] | None = None,
    paper: np.ndarray | None = None,
    *,
    bleed: bool = True,
) -> np.ndarray:
    """Turn an accumulator into ink: saturate, gate on the paper, then bleed.

    Saturating with 1 - exp(-acc) is what stops a crossing from doubling: two
    strokes over each other reach the same black as one heavy one.

    The gate is where the reservoir and the directional break land, rather than
    inside `stamp`: a per-sample gate is diluted by the splat and then by the
    saturation, and what comes out is a mark that is evenly thinner instead of
    one that breaks.

    Args:
        acc: The ink accumulator.
        b: The brush.
        sheet: The paper's noise fields.
        aux: The accumulators `stamp` filled alongside the ink, when the brush
            asked for them.
        paper: The paper's own height on the accumulator's grid, when the ink
            is painted on a finer grid than the sheet. `sheet.paper` when it is
            not given, which is every caller that paints on the plate itself.
        bleed: Whether to wick the mark's edge out here. Off when the ink is
            painted on a finer grid: the bleed is a blur, a blur costs the same
            whatever its radius, and doing it after the reduce is cheaper by
            the square of the grid and no different to look at.

    Returns:
        Density in 0 to 1.
    """
    if not acc.any():
        return np.zeros_like(acc)
    pap = sheet.paper if paper is None else paper
    # Where nothing was laid the density is 1 - exp(0) = 0, and 0 times a gate
    # of 0 or more is +0, so only the laid pixels are worked out. A brush drier
    # than 1 can gate below 0 and turn those zeros to -0: it is worked out
    # everywhere, so the bits are the same either way.
    laid = acc != 0 if b.dry <= 1.0 else np.ones(acc.shape, bool)
    sub = None if aux is None else {name: v[laid] for name, v in aux.items()}
    out = _gated(acc[laid], pap[laid], b, sub)
    dens = np.zeros(acc.shape, out.dtype)
    dens[laid] = out
    if bleed:
        dens = _bleed(dens, b)
    return np.clip(dens, 0.0, 1.0, out=dens)


def _gated(
    acc: np.ndarray, pap: np.ndarray, b: Brush, aux: dict[str, np.ndarray] | None
) -> np.ndarray:
    """The saturated deposit times the paper gate, element by element, before any clip."""
    dens = 1.0 - np.exp(-acc)
    if aux is None:
        gate = 1.0 - b.dry * (1.0 - np.clip((pap - b.thr) * 5.5 + 0.5, 0, 1))
    else:
        safe = np.maximum(acc, F32(1e-6))
        tooth = pap
        if "tooth" in aux:
            # Matched to the paper's own mean and spread under the mark, so the
            # flag swaps the direction of the break and nothing else: a texture
            # with more contrast than the paper would gate less often and come
            # out darker, which is not what the flag is for. `dir_gain` above 1
            # is then a deliberate ask for a harsher tooth than the paper's.
            here = acc > 0
            r = aux["tooth"] / safe
            src, dst = r[here], pap[here]
            k = b.dir_gain * float(dst.std()) / max(float(src.std()), 1e-4)
            streak = np.clip((r - float(src.mean())) * k + float(dst.mean()), 0.0, 1.0)
            tooth = pap * (1.0 - b.dir_mix) + streak * b.dir_mix
        thr, dry, slope = b.thr, b.dry, 5.5
        if "res" in aux:
            # A harder gate, so an empty brush skips rather than fades. It comes
            # with the reservoir, which is what raises the threshold under it.
            slope = 8.0
            # How wet the brush was where each pixel was laid down. An empty
            # brush needs higher paper to make a mark, so the gate tightens
            # along the stroke rather than breaking the whole mark at once.
            spent = 1.0 - np.clip(aux["res"] / safe, 0.0, 1.0)
            thr = np.minimum(b.thr + 0.20 * spent, 0.72)
            dry = np.minimum(b.dry * (0.85 + 0.5 * spent), 1.0)
        gate = 1.0 - dry * (1.0 - np.clip((tooth - thr) * slope + 0.5, 0, 1))
    return dens * gate


def _bleed(dens: np.ndarray, b: Brush) -> np.ndarray:
    """The mark's soft edge: what the paper wicks out past the bristles."""
    if b.bleed <= _MIN_BLEED_PX:
        return dens
    return np.clip(np.maximum(dens, blur(dens, b.bleed) * 1.35), 0, 1)


def _reduce(a: np.ndarray, h: int, w: int) -> np.ndarray:
    """One plane Lanczos-reduced to the plate's own grid, a whole number of times coarser.

    Lanczos rather than an area mean because the mark's edge is what is being
    saved: an area mean is a box filter and leaves the stair it was asked to
    remove. It overshoots a hard edge slightly, which is why the result is
    clipped back into range.

    A plate is mostly bare and a bare stretch reduces to 0, so only the parts with
    ink in reach are filtered. Each part is cut on the plate's grid with enough bare
    paper round its ink (`_REDUCE_REACH_PX`) that the result is the whole plane's, to
    the bit. The filter runs across and then down in calls of their own, because in one
    call Pillow takes the two in an order that depends on the part's shape, which would
    change the last bit.

    Source: `lanczos` in docs/explanation/references.md.
    """
    k = a.shape[0] // h
    out = np.zeros((h, w), F32)
    rows = a.any(axis=1).reshape(h, k).any(axis=1)
    for top, foot in _runs(rows):
        band = a[top * k : foot * k]
        for left, right in _runs(band.any(axis=0).reshape(w, k).any(axis=1)):
            part = Image.fromarray(np.ascontiguousarray(band[:, left * k : right * k], F32), "F")
            across = part.resize((right - left, part.height), Image.Resampling.LANCZOS)
            small = across.resize((right - left, foot - top), Image.Resampling.LANCZOS)
            out[top:foot, left:right] = np.clip(np.asarray(small, F32), 0.0, 1.0)
    return out


def _runs(inked: np.ndarray) -> list[tuple[int, int]]:
    """The stretches of a row or column within `_REDUCE_REACH_PX` of ink, as start and stop."""
    reach = _REDUCE_REACH_PX
    near = np.convolve(inked, np.ones(2 * reach + 1))[reach : reach + len(inked)] > 0
    ends = np.flatnonzero(np.diff(near, prepend=False, append=False))
    return [(int(start), int(stop)) for start, stop in ends.reshape(-1, 2)]


class InkPad:
    """One class's ink, painted on the plate's grid or on a finer one.

    The plate is written at `supersample` times the display size and shown at
    up to one render pixel per device pixel, so the ink's own grid is what the
    eye reads as pixelation: a lane is under four render pixels wide and its
    splat lands on a visible stair. `ink_ss` paints the whole ink pipeline, the
    saturation and the paper gate included, on a grid that many times finer and
    Lanczos-reduces the density back. A line is laid on the finer grid centre
    to centre: the centre of plate pixel `i` is fine pixel
    `i * ink_ss + (ink_ss - 1) / 2`. Doing it after the gate rather than before
    is the point: the reduce then averages ink, which is what the eye does,
    instead of averaging deposits and gating the average.

    At `ink_ss` of 1 the pad is the plate's own accumulator and every brush is
    stamped unscaled.
    """

    def __init__(self, shape: tuple[int, int], b: Brush, style: BrushStyle) -> None:
        """Open an accumulator for one class.

        Args:
            shape: The plate's pixel shape.
            b: The brush the class is read back with, for the accumulators its
                flags need.
            style: The brush style, for the grid and the joining.
        """
        self.h, self.w = shape
        self.ss = max(int(style.ink_ss), 1)
        self.tol = style.ink_join_tol_px if style.ink_joins else 0.0
        self.acc = np.zeros((self.h * self.ss, self.w * self.ss), F32)
        self.aux = ink_aux(self.acc.shape, b)
        self._brushes: dict[int, Brush] = {}

    def _at(self, b: Brush) -> Brush:
        """This brush on the pad's own grid, made once per brush."""
        got = self._brushes.get(id(b))
        if got is None:
            got = self._brushes[id(b)] = scaled_brush(b, self.ss)
        return got

    def _on_grid(self, line: np.ndarray) -> np.ndarray:
        """A render-pixel polyline on the pad's grid, pixel centre on pixel centre."""
        return line * self.ss + (self.ss - 1) / 2 if self.ss > 1 else line

    def lay(
        self,
        items: list[tuple[Brush, np.ndarray]],
        seed: int,
        profiles: list[np.ndarray | None] | None = None,
    ) -> None:
        """Stamp a class's strokes, each from a generator of its own.

        With joining off the strokes are stamped in the order they arrive, one
        polyline at a time. With it on
        they are grouped by brush, in first-seen order, and the ways in each
        group are chained end to end first.

        Each stroke's bristle pattern is drawn from a generator keyed by the seed
        and the stroke's own points, rounded to the render pixel
        (`ink.keyed.line_key`), plus how many strokes with the same key came before
        it in this call. So a stroke that changes, or draws more or less, moves no
        other stroke, and the same strokes laid again lay the same bristles.

        Args:
            items: Brush and polyline per stroke, in render pixels.
            seed: The seed every stroke's generator is keyed from.
            profiles: A width profile per stroke, or None per stroke that wants
                none. Chaining is skipped when they are given: two strokes
                joined end to end are one stroke and their two profiles are
                not, and lettering does not want its glyphs chained anyway.
        """
        strokes: list[tuple[Brush, np.ndarray, np.ndarray | None]]
        if profiles is not None:
            strokes = [(b, line, prof) for (b, line), prof in zip(items, profiles, strict=True)]
        elif self.tol <= 0:
            strokes = [(b, line, None) for b, line in items]
        else:
            groups: dict[int, tuple[Brush, list[np.ndarray]]] = {}
            for b, line in items:
                groups.setdefault(id(b), (b, []))[1].append(line)
            strokes = [
                (b, line, None)
                for b, lines in groups.values()
                for line in chain_lines(lines, self.tol)
            ]
        seen: dict[tuple[int, int], int] = {}
        for b, line, prof in strokes:
            key = line_key(line, _KEY_GRID_PX)
            nth = seen[key] = seen.get(key, -1) + 1
            stamp(
                self.acc,
                self._on_grid(line),
                self._at(b),
                keyed_rng(seed, *key, nth),
                aux=self.aux,
                wprof=prof,
            )

    def any(self) -> bool:
        """Whether anything was laid down."""
        return bool(self.acc.any())

    def read(self, b: Brush, sheet: Sheet) -> np.ndarray:
        """The class's density on the plate's own grid.

        Args:
            b: The brush the class is read back with.
            sheet: The paper's noise fields, on the plate's grid.

        Returns:
            Density in 0 to 1, `(plate h, plate w)`.
        """
        if self.ss == 1:
            return ink_density(self.acc, b, sheet, self.aux)
        paper = sheet._paper_on(*self.acc.shape)
        dens = ink_density(self.acc, self._at(b), sheet, self.aux, paper, bleed=False)
        return _bleed(_reduce(dens, self.h, self.w), b)
