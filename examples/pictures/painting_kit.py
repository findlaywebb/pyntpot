"""What the ten showpieces share: a page to paint on, and fields to paint with.

`Page` is a sheet, its paper and the picture so far, with the three things a showpiece does to
it: glaze, letter, write. `depth` is how far each pixel is from an outline's points. `layer` names
a pigment as the painter's tubes are named. `paint_from_command` is the scripts' command line.

The arrays a wash, a hatching or a mask is given come from `pyntpot.ink`: `filled`, `resized`,
`blurred`, `ramp` and `edge_distance`.

It is a helper, not a picture. A showpiece copied elsewhere needs it beside it.
"""

import argparse
import dataclasses
import logging
from collections.abc import Sequence
from pathlib import Path
from typing import Protocol, Self

import numpy as np

from pyntpot.ink import (
    Canvas,
    Colour,
    PaperStyle,
    PigmentLayer,
    Sheet,
    composite,
    paper_plate,
    pigment,
    resized,
    rgb,
    save_image,
)
from pyntpot.letters import NibGroups, NibStyle, Setting, write_over

logger = logging.getLogger(__name__)

#: How many pixels apart `depth` measures.
_DEPTH_STEP = 6
#: The ink the pictures are lettered in.
INK = "#33291f"


class Painter(Protocol):
    """A showpiece's `main`: paint the picture at a width into a directory, and say where."""

    def __call__(self, out_dir: Path, size: int = ...) -> Path:
        """Paint it."""
        ...


@dataclasses.dataclass(frozen=True)
class Page:
    """A sheet of paper and what is painted on it so far."""

    sheet: Sheet
    style: PaperStyle
    image: np.ndarray

    @classmethod
    def blank(
        cls,
        w: int,
        h: int,
        *,
        seed: int,
        tint: str = "",
        damp: float = 1.0,
        wet_share: float = 1.0,
    ) -> Self:
        """Bare paper, `w` by `h` pixels, cream or the tint given.

        A sheet is wetter in some places than in others, and washes go soft where it is. `damp` is
        the sheet's own, and under 1 is a drier one, on which edges stay crisp all over.
        `wet_share` multiplies the field itself, as `damp` did here at first, and a wash reads that field
        for how deep it lies too: the first ten pictures are painted with it, and a new one wants `damp`.
        """
        style = PaperStyle(paper_foxing=0.03)
        if tint:
            style = dataclasses.replace(style, paper_hex=Colour(tint))
        sheet = Sheet(w=w, h=h, gran_px=4.0, seed=seed, fibre=0.25, damp=damp)
        sheet.wet *= wet_share
        return cls(sheet, style, paper_plate(sheet, Canvas.pixels(w=w, h=h), style))

    def grid(self) -> tuple[np.ndarray, np.ndarray]:
        """Each pixel's x and y."""
        y, x = np.mgrid[0 : self.sheet.h, 0 : self.sheet.w].astype(np.float32)
        return x, y

    def panel(self, left: float, top: float, right: float, bottom: float) -> np.ndarray:
        """A coverage mask of a rectangle, its edges in pixels."""
        x, y = self.grid()
        inside = (x >= left) & (x < right) & (y >= top) & (y < bottom)
        return inside.astype(np.float32)

    def glaze(self, layers: Sequence[PigmentLayer]) -> Self:
        """The page with these pigments laid over it together."""
        return dataclasses.replace(self, image=composite(list(layers), self.image, self.style))

    def letter(self, words: Sequence[Setting], *, pen_px: float, ink: str = INK) -> Self:
        """The page with words written on it, with no wash behind them.

        `pen_px` is the pen's width for words 20 pixels high; it is wider for larger ones.
        """
        nib = NibStyle(label_ink=Colour(ink), label_pen_width_px=pen_px, label_backing_wash=False)
        written = write_over(
            self.image,
            words,
            NibGroups(nib=nib),
            gran_px=self.sheet.gran_px,
            seed=self.sheet.seed,
        )
        return dataclasses.replace(self, image=written)

    def write(self, path: Path) -> Path:
        """Save the page as a picture, and return where."""
        path.parent.mkdir(parents=True, exist_ok=True)
        save_image(np.clip(self.image, 0, 1), path, seed=self.sheet.seed)
        logger.info("wrote %s", path)
        return path


def layer(density: np.ndarray, name: str, transparency: float | None = None) -> PigmentLayer:
    """A density in a named pigment, as `composite` takes it; the pigment's own transparency if none is given."""
    paint = pigment(name)
    clear = paint.transparency if transparency is None else transparency
    laid = np.clip(density, 0, 1).astype(np.float32)
    return (laid, rgb(paint.colour)) if clear is None else (laid, rgb(paint.colour), clear)


def depth(outline: np.ndarray, w: int, h: int) -> np.ndarray:
    """How far each pixel is from an outline's points, in pixels."""
    n = _DEPTH_STEP
    y, x = (np.mgrid[0 : h // n + 1, 0 : w // n + 1] + 0.5) * n
    near = np.full(x.shape, np.inf)
    for px, py in outline:
        near = np.minimum(near, (x - px) ** 2 + (y - py) ** 2)
    big = resized(np.sqrt(near), w=x.shape[1] * n, h=x.shape[0] * n)
    return big[:h, :w]


def paint_from_command(paint: Painter, about: str, size: int) -> None:
    """Read an output directory and a width from the command line, and paint the picture."""
    ask = argparse.ArgumentParser(description=about.splitlines()[0])
    ask.add_argument("out_dir", type=Path, help="the directory the PNG is written into")
    ask.add_argument("--size", type=int, default=size, help="the picture's width in pixels")
    given = ask.parse_args()
    logging.basicConfig(level=logging.INFO)
    paint(given.out_dir, size=given.size)
