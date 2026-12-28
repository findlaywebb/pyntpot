"""What the pictures made of wet paint share: a small board to compose on, and a wash that is worked from it.

`Easel` holds a sheet of watercolour paper and a board of fixed size on which the shapes are drawn. A shape is
worked out on the board and carried up to the sheet when it is painted, so a proof and the print have the same
shapes, and only the water knows how large the paper is.

It is a helper, not a picture.
"""

import dataclasses
import logging
from collections.abc import Mapping
from pathlib import Path
from typing import Self

import numpy as np
from abstract_kit import clouds

from pyntpot.ink import (
    Canvas,
    Colour,
    PaperStyle,
    Pigment,
    PigmentLayer,
    Sheet,
    WetWash,
    composite,
    paper_plate,
    resized,
    save_image,
)

logger = logging.getLogger(__name__)

#: The board's width in cells, whatever the picture's.
BOARD = 720

#: How much of each pigment a fill is given, by name or by the pigment itself: a number, or a field of the board.
Colours = Mapping[str, float | np.ndarray] | Mapping[str | Pigment, float | np.ndarray]


@dataclasses.dataclass(frozen=True)
class Paper:
    """The paper a picture is painted on: its width and height, its kind and its tint.

    `full` is the picture's width in pixels at full size, and `tall` its height as a share of that.
    """

    full: int
    tall: float
    kind: str
    tint: str


@dataclasses.dataclass
class Easel:
    """A sheet of paper, the board its picture is composed on, and the washes that have dried on it.

    `x` and `y` are each board cell's place, in shares of the picture's width. `hand` is the generator the shapes
    are drawn from; the paper has one of its own.
    """

    sheet: Sheet
    style: PaperStyle
    x: np.ndarray
    y: np.ndarray
    hand: np.random.Generator
    layers: list[PigmentLayer] = dataclasses.field(default_factory=list)

    @classmethod
    def of(cls, paper: Paper, size: int, *, seed: int) -> Self:
        """Bare paper `size` pixels wide: the picture itself, or a proof of it when that is under its full width.

        Water costs as much in a proof as in the print. So under a third of its width the paper is a smaller
        sheet, with larger marks on it, and only the composition is the picture's.
        """
        high = round(round(paper.full * paper.tall) * size / paper.full)
        scale = max(size / paper.full, 1 / 3)
        sheet = Sheet(w=size, h=high, gran_px=4.0, seed=seed, kind=paper.kind, scale=scale)
        style = PaperStyle(paper_hex=Colour(paper.tint), paper_foxing=0.03, paper_vignette=0.0)
        y, x = np.mgrid[: round(BOARD * paper.tall), :BOARD].astype(np.float32) + 0.5
        hand = np.random.default_rng(seed + 100)
        return cls(sheet, style, x / BOARD, y / BOARD, hand)

    def clouds(self, across: float, octaves: int = 3) -> np.ndarray:
        """Smooth noise on the board, `across` lumps to its longer side, with a mean of 0 and a spread of 1."""
        return clouds(self.hand, self.x.shape, across, octaves)

    def carried(self, field: np.ndarray) -> np.ndarray:
        """A field of the board on the sheet's own pixels, held to 0 to 1; one that is there already is left alone."""
        if field.shape != (self.sheet.h, self.sheet.w):
            field = resized(field, w=self.sheet.w, h=self.sheet.h)
        return np.clip(field, 0, 1)

    def edged(self, inside: np.ndarray) -> np.ndarray:
        """A shape on the sheet from how far inside its edge each place of the board is, in shares of the width.

        The edge is cut on the sheet and not on the board, whose cells are three pixels of the print. A soft edge
        would be torn by the paper's tooth, all over alike.
        """
        away = resized(inside, w=self.sheet.w, h=self.sheet.h) * self.sheet.w
        return np.clip(away + 0.5, 0, 1).astype(np.float32)

    def wash(
        self,
        *,
        tilt: tuple[float, float] = (0.0, 0.0),
        masked: np.ndarray | None = None,
        seed: int = 0,
    ) -> WetWash:
        """A dry sheet to work a wash on: `dry` it and add what it gives to `layers`."""
        return WetWash(self.sheet, tilt=tilt, masked=masked, seed=seed)

    def fill(
        self,
        wash: WetWash,
        cover: np.ndarray,
        colours: Colours,
        *,
        water: float = 1.0,
        dryness: np.ndarray | None = None,
    ) -> None:
        """Lay water and colour with a wide brush, each given on the board or, as `edged` gives it, on the sheet.

        No colours at all is clean water.
        """
        paints: dict[str | Pigment, float | np.ndarray] = {
            name: self.carried(much) if isinstance(much, np.ndarray) else much
            for name, much in colours.items()
        }
        dry = 0.0 if dryness is None else self.carried(dryness)
        wash.fill(self.carried(cover), paints, water=water, dryness=dry)

    def write(self, path: Path) -> Path:
        """Lay every wash that has dried over the paper, save the picture and return where."""
        path.parent.mkdir(parents=True, exist_ok=True)
        paper = paper_plate(self.sheet, Canvas.pixels(w=self.sheet.w, h=self.sheet.h), self.style)
        image = np.clip(composite(self.layers, paper, self.style), 0, 1)
        save_image(image, path, seed=self.sheet.seed)
        logger.info("wrote %s", path)
        return path
