"""What the natural-history plates share: a plate to paint on, a small part of it at a time.

`Plate` is the paper and what is painted on it so far. `Plate.patch` gives a `Patch`, a window of it: a plate
holds many small things on a large sheet, and one egg or one wing is worked over its own window. Everything
is said in full-size pixels, and a patch turns them into the pixels it is painted in, so one script paints both the
picture and its proof. `write` letters it. `loose_ring` is an
outline a colourist's brush went round, and `soft_noise` a slow unevenness for a wash.

It is a helper, not a picture. A picture copied elsewhere needs it, and `painting_kit.py`, beside it.
"""

import copy
import dataclasses
import math
from collections.abc import Mapping, Sequence
from typing import Self

import numpy as np

from pyntpot.ink import (
    Canvas,
    PaperStyle,
    Pen,
    PigmentLayer,
    Sheet,
    composite,
    filled,
    ink_lines,
    paper_plate,
    pigment,
    resized,
    rgb,
)
from pyntpot.letters import InkingStyle, Setting, inscribe

#: A sheet's noise fields, which a window of it takes its part of.
_FIELDS = ("paper", "coarse", "fine", "wet", "gran")
#: The room left round what is painted in a window, in full-size pixels: how far a wash's edge reaches.
ROOM = 24.0


@dataclasses.dataclass
class Plate:
    """A sheet of paper and what is painted on it so far."""

    sheet: Sheet
    style: PaperStyle
    image: np.ndarray

    @classmethod
    def blank(cls, w: float, h: float, *, scale: float, seed: int, style: PaperStyle) -> Self:
        """Bare paper, `w` by `h` full-size pixels, painted at a scale."""
        wide, high = round(w * scale), round(h * scale)
        sheet = Sheet(w=wide, h=high, gran_px=4.0, seed=seed, fibre=0.25, scale=scale, damp=0.25)
        return cls(sheet, style, paper_plate(sheet, Canvas.pixels(w=wide, h=high), style))

    def patch(self, left: float, top: float, right: float, bottom: float) -> "Patch":
        """The window that holds a box, in full-size pixels, with room round it for a wash's edge."""
        scale, high, wide = self.sheet.scale, self.sheet.h, self.sheet.w
        low = [max(math.floor((at - ROOM) * scale), 0) for at in (top, left)]
        most = zip((bottom, right), (high, wide), strict=True)
        rows, columns = (
            slice(start, max(min(math.ceil((at + ROOM) * scale), size), start + 8))
            for start, (at, size) in zip(low, most, strict=True)
        )
        part = copy.copy(self.sheet)
        for name in _FIELDS:
            setattr(part, name, getattr(self.sheet, name)[rows, columns])
        part.h, part.w = part.paper.shape
        return Patch(self, part, rows, columns)

    def whole(self) -> "Patch":
        """The window that is the whole plate."""
        return self.patch(0, 0, self.sheet.w / self.sheet.scale, self.sheet.h / self.sheet.scale)


@dataclasses.dataclass(frozen=True)
class Patch:
    """A window of a plate, spoken to in the plate's own full-size pixels."""

    plate: Plate
    sheet: Sheet
    rows: slice
    columns: slice

    def grid(self) -> tuple[np.ndarray, np.ndarray]:
        """Each pixel's x and y on the plate, in full-size pixels."""
        y, x = np.mgrid[self.rows, self.columns].astype(np.float32)
        return (x + 0.5) / self.sheet.scale, (y + 0.5) / self.sheet.scale

    def inside(self, points: np.ndarray) -> np.ndarray:
        """Points of the plate in the window's own pixels."""
        return np.asarray(points, float) * self.sheet.scale - (self.columns.start, self.rows.start)

    def filled(self, shapes: Sequence[np.ndarray]) -> np.ndarray:
        """A coverage mask of closed outlines."""
        if not len(shapes):
            return np.zeros((self.sheet.h, self.sheet.w), np.float32)
        return filled([self.inside(shape) for shape in shapes], w=self.sheet.w, h=self.sheet.h)

    def inked(self, lines: Sequence[np.ndarray], pen: Pen, *, seed: int = 0) -> np.ndarray:
        """Lines drawn with a pen, as a density."""
        return ink_lines([self.inside(line) for line in lines], pen, self.sheet, seed=seed)

    def glaze(self, layers: Sequence[PigmentLayer]) -> None:
        """Lay these over the plate together."""
        here = self.plate.image[self.rows, self.columns]
        self.plate.image[self.rows, self.columns] = composite(list(layers), here, self.plate.style)


def paint(density: np.ndarray, name: str, covers: float | None = None) -> PigmentLayer:
    """A density in a named pigment or a `#rrggbb`, as `composite` takes it.

    `covers` is how much of what is under it the paint hides, 0 to 1, for a colour with no name: 0.9 is body colour.
    """
    of = pigment(name)
    clear = of.transparency if covers is None else covers
    laid = np.clip(density, 0, 1).astype(np.float32)
    return (laid, rgb(of.colour)) if clear is None else (laid, rgb(of.colour), clear)


def mixed(density: np.ndarray, mix: Mapping[str, float]) -> list[PigmentLayer]:
    """One wash of several pigments, each with its strength."""
    return [paint(density * share, name) for name, share in mix.items()]


def soft_noise(patch: Patch, cell_px: float, seed: int) -> np.ndarray:
    """Slow unevenness over a window, about -1 to 1, its patches `cell_px` across."""
    h, w = patch.sheet.h, patch.sheet.w
    cell = max(cell_px * patch.sheet.scale, 2.0)
    coarse = np.random.default_rng(seed).normal(
        size=(math.ceil(h / cell) + 3, math.ceil(w / cell) + 3)
    )
    return np.clip(resized(coarse, w=w, h=h) * 0.6, -1, 1)


def loose_ring(ring: np.ndarray, by_px: float, seed: int) -> np.ndarray:
    """A closed outline as a second pass of the brush would go round it, up to about `by_px` off."""
    rng = np.random.default_rng(seed)
    turn = np.linspace(0, 2 * np.pi, len(ring), endpoint=False)
    out = np.asarray(ring, float).copy()
    for wave in range(1, 6):
        for axis in (0, 1):
            out[:, axis] += (
                by_px / wave * rng.normal() * 0.6 * np.sin(wave * turn + rng.uniform(0, 7))
            )
    return out


def write(plate: Plate, words: Sequence[Setting], how: InkingStyle, *, seed: int) -> None:
    """Letter the plate. Each setting is said in full-size pixels, and set in the pixels it is painted in."""
    scale = plate.sheet.scale
    put = [
        dataclasses.replace(
            one,
            size=one.size * scale,
            anchor=None if one.anchor is None else (one.anchor[0] * scale, one.anchor[1] * scale),
            path=None if one.path is None else np.asarray(one.path) * scale,
        )
        for one in words
    ]
    plate.image = inscribe(plate.image, put, plate.sheet, how, seed=seed)
