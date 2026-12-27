"""What the natural-history plates share: a plate to paint on, a small part of it at a time.

`Plate` is the paper and what is painted on it so far. `Plate.patch` gives a `Patch`, a window of it: a plate
holds many small things on a large sheet, and one egg or one wing is worked over its own window. Everything
is said in full-size pixels, and a patch turns them into the pixels it is painted in, so one script paints both the
picture and its proof. `word` and `lettered` are the only places a plate's words are set. `loose_ring` is an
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
    Colour,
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
from pyntpot.letters import NibGroups, NibStyle, Setting, write_over

#: A sheet's noise fields, which a window of it takes its part of.
_FIELDS = ("paper", "coarse", "fine", "wet", "gran")
#: The room left round what is painted in a window, in full-size pixels: how far a wash's edge reaches.
ROOM = 24.0
#: The ink the plates are lettered in, a printer's brown black.
INK = "#3a3029"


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
        sheet = Sheet(w=wide, h=high, gran_px=4.0, seed=seed, fibre=0.25, scale=scale, damp=0.6)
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


def paint(density: np.ndarray, name: str) -> PigmentLayer:
    """A density in a named pigment or a `#rrggbb`, as `composite` takes it."""
    of = pigment(name)
    laid = np.clip(density, 0, 1).astype(np.float32)
    return (
        (laid, rgb(of.colour)) if of.transparency is None else (laid, rgb(of.colour), of.transparency)
    )


def mixed(density: np.ndarray, mix: Mapping[str, float]) -> list[PigmentLayer]:
    """One wash of several pigments, each with its strength."""
    return [paint(density * share, name) for name, share in mix.items()]


def soft_noise(patch: Patch, cell_px: float, seed: int) -> np.ndarray:
    """Slow unevenness over a window, about -1 to 1, its patches `cell_px` across."""
    h, w = patch.sheet.h, patch.sheet.w
    cell = max(cell_px * patch.sheet.scale, 2.0)
    coarse = np.random.default_rng(seed).normal(size=(math.ceil(h / cell) + 3, math.ceil(w / cell) + 3))
    return np.clip(resized(coarse, w=w, h=h) * 0.6, -1, 1)


def loose_ring(ring: np.ndarray, by_px: float, seed: int) -> np.ndarray:
    """A closed outline as a second pass of the brush would go round it, up to about `by_px` off."""
    rng = np.random.default_rng(seed)
    turn = np.linspace(0, 2 * np.pi, len(ring), endpoint=False)
    out = np.asarray(ring, float).copy()
    for wave in range(1, 6):
        for axis in (0, 1):
            out[:, axis] += by_px / wave * rng.normal() * 0.6 * np.sin(wave * turn + rng.uniform(0, 7))
    return out


@dataclasses.dataclass(frozen=True, kw_only=True)
class Words:
    """How a plate's words are set: how large, how far they lean, their pen and their ink."""

    size: float = 30.0
    slant: float = 0.0
    pen: float = 1.7
    ink: str = INK
    tracking: float = 0.0


def word(text: str, at: tuple[float, float], how: Words, align: str = "middle") -> tuple[Setting, Words]:
    """A text to letter at a place, in full-size pixels, with how it is set."""
    lean = how.slant
    return Setting(text, how.size, anchor=at, align=align, slant=lean, tracking=how.tracking), how


def lettered(plate: Plate, words: Sequence[tuple[Setting, Words]], *, seed: int) -> None:
    """Write the words on the plate, each kind with its own pen."""
    scale = plate.sheet.scale
    for kind in dict.fromkeys(how for _, how in words):
        put = [
            dataclasses.replace(
                one, size=one.size * scale, anchor=(one.anchor[0] * scale, one.anchor[1] * scale)
            )
            for one, how in words
            if how == kind and one.anchor is not None
        ]
        nib = NibStyle(
            label_ink=Colour(kind.ink),
            label_pen_width_px=kind.pen * scale,
            label_backing_wash=False,
        )
        plate.image = write_over(
            plate.image, put, NibGroups(nib=nib), gran_px=4.0 * scale, seed=seed
        )
