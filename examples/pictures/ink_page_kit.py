"""The sheet the five brush pictures share: absorbent paper, its ink, and a seal of our own.

`InkPage` is a sheet and the ink on it so far. It takes strokes in full-size pixels, lays them dry or
wet into one another, and at the end glazes the soot over the paper. `seal` cuts a leaf or a mountain
in relief, unevenly pressed, for the cinnabar: neutral figures, and nobody's name.

It is a helper, not a picture. A picture copied elsewhere needs it beside it, with `painting_kit.py`
and `ink_strokes_kit.py`.
"""

import dataclasses
from collections.abc import Sequence
from pathlib import Path
from typing import Literal, Self

import numpy as np
from ink_strokes_kit import to_scale
from painting_kit import layer

from pyntpot.ink import (
    BrushStroke,
    Canvas,
    Colour,
    PaperStyle,
    Sheet,
    blurred,
    brush_mark,
    composite,
    filled,
    lay_strokes,
    paper_plate,
    ramp,
    rgb,
    save_image,
)

type Figure = Literal["leaf", "mountain"]
type Soot = Literal["pine_soot", "oil_soot"]

#: The figures a seal may hold, in shares of its side, the origin at its top left.
_LEAF = ((0.50, 0.12), (0.66, 0.30), (0.72, 0.52), (0.64, 0.74), (0.50, 0.90))
_PEAKS = ((0.12, 0.84), (0.30, 0.44), (0.40, 0.58), (0.56, 0.18), (0.74, 0.60), (0.80, 0.52))
#: Old cinnabar paste, duller than the pigment new from its pot, and how much shows through it.
_PASTE, _PASTE_CLEAR = "#9d3a2c", 0.62
#: A seal's frame, as shares of its side: how far in it stands, and how thick it is.
_FRAME, _THICK = 0.03, 0.075


@dataclasses.dataclass
class InkPage:
    """A sheet of absorbent paper and the ink on it so far.

    Attributes:
        sheet: The paper's fields.
        style: Its colour and how it has aged.
        ink: The density of soot, which each call to `lay` adds to.
        soot: What the ink is made of: pine soot is cool and matt, and oil soot warm.
    """

    sheet: Sheet
    style: PaperStyle
    ink: np.ndarray
    soot: Soot = "pine_soot"

    @classmethod
    def blank(cls, full: tuple[int, int], scale: float, *, seed: int, tint: str) -> Self:
        """Bare paper of a colour: `full` is its width and height before `scale`."""
        w, h = (round(side * scale) for side in full)
        sheet = Sheet(
            w=w,
            h=h,
            gran_px=3.0,
            seed=seed,
            fibre=0.35,
            fibre_stretch=9.0,
            fibre_angle=0.0,
            damp=0.0,
            scale=scale,
        )
        style = PaperStyle(
            paper_hex=Colour(tint),
            paper_tooth=0.035,
            paper_pulp=0.12,
            paper_edge="aged",
            paper_worn=0.12,
            paper_vignette=0.22,
        )
        return cls(sheet, style, np.zeros((h, w), np.float32))

    def lay(self, strokes: Sequence[BrushStroke], *, run_px: float = 0.0) -> None:
        """Lay strokes given in full-size pixels; `run_px` over 0 lays them wet together."""
        self.ink = lay_strokes(self.ink, to_scale(strokes, self.sheet), self.sheet, run_px=run_px)

    def lay_fading(self, stroke: BrushStroke, left: float) -> None:
        """Lay one stroke whose ink thins as it goes, to a share `left` of its tone at the end.

        A brush touched to dark ink over grey gives up the dark first.
        """
        points = np.asarray(stroke.points, np.float64) * self.sheet.scale
        mark = brush_mark(stroke.scaled(self.sheet.scale), self.sheet)
        x0, y0, x1, y1 = mark.box
        y, x = np.mgrid[y0:y1, x0:x1].astype(np.float32)
        (ax, ay), (bx, by) = points[0], points[-1]
        gone = ((x - ax) * (bx - ax) + (y - ay) * (by - ay)) / ((bx - ax) ** 2 + (by - ay) ** 2)
        thinned = mark.ink * (1 - (1 - left) * ramp(gone, 0.15, 0.95))
        under = self.ink[y0:y1, x0:x1]
        self.ink[y0:y1, x0:x1] = 1 - (1 - under) * (1 - thinned)

    def creep(self, reach_px: float, tone: float = 0.34) -> None:
        """Let the ink run on into the paper: in uneven lobes where it lies wet, and not where it is dry.

        `reach_px` is about how far it goes, and `tone` how dark the fringe is beside the stroke.
        It is drawn and not simulated. Its edges also lose the last of their straightness.
        """
        rng = np.random.default_rng([self.sheet.seed, 71])
        h, w = self.ink.shape
        y, x = np.mgrid[0:h, 0:w]
        shaken = [
            2.6 * self.sheet.scale * _evened(self.sheet.noise(size, 2, rng)) for size in (7.0, 7.0)
        ]
        rows = np.clip(np.rint(y + shaken[0]), 0, h - 1).astype(int)
        columns = np.clip(np.rint(x + shaken[1]), 0, w - 1).astype(int)
        torn = self.ink[rows, columns]
        # A stroke is wet where ink lies thick over the whole reach, so a dry hair has no fringe.
        lies = blurred(self.ink, reach_px * self.sheet.scale)
        lobes = 0.10 * _evened(self.sheet.noise(1.6 * reach_px, 3, rng))
        fringe = tone * ramp(lies + lobes * ramp(lies, 0.05, 0.3), 0.20, 0.46)
        self.ink = np.maximum(torn, fringe * np.minimum(1.0, 1.6 * lies + 0.35)).astype(np.float32)

    def painted(self, paste: np.ndarray | None = None) -> np.ndarray:
        """The paper with its soot, and a seal's paste if there is one, as an image."""
        canvas = Canvas.pixels(w=self.sheet.w, h=self.sheet.h)
        image = paper_plate(self.sheet, canvas, self.style)
        image = composite([layer(self.ink, self.soot)], image, self.style)
        if paste is None:
            return image
        return composite([(paste, rgb(_PASTE), _PASTE_CLEAR)], image, self.style)

    def save(self, image: np.ndarray, path: Path) -> Path:
        """Write an image as a picture, and return where."""
        path.parent.mkdir(parents=True, exist_ok=True)
        save_image(np.clip(image, 0, 1), path, seed=self.sheet.seed)
        return path

    def write(self, path: Path, paste: np.ndarray | None = None) -> Path:
        """Save the page as a picture, and return where."""
        return self.save(self.painted(paste), path)


def _evened(field: np.ndarray) -> np.ndarray:
    """A field about 0, with a spread of 1."""
    return (field - field.mean()) / max(float(field.std()), 1e-6)


def seal(page: InkPage, at: tuple[float, float], side_px: float, figure: Figure) -> np.ndarray:
    """Cinnabar paste from a square seal cut in relief: a frame, and a leaf or a mountain in it.

    `at` is its top left in full-size pixels. The stone is chipped, not quite square to the sheet, and
    pressed harder at one corner.
    """
    sheet = page.sheet
    rng = np.random.default_rng(sheet.seed + 5)

    def placed(shape: Sequence[tuple[float, float]] | np.ndarray) -> np.ndarray:
        """A shape in the seal's own shares, turned a little, in render pixels."""
        x, y = np.asarray(shape, float).T
        turn = 0.02
        turned = np.stack([x - turn * y, y + turn * x], axis=1)
        return (np.asarray(at) + side_px * turned) * sheet.scale

    def square(inset: float) -> np.ndarray:
        """A square as a hand cuts one: its corners rubbed, its sides not true."""
        low, high, nick = inset, 1 - inset, 0.03
        corners = [
            (low + nick, low), (0.5, low), (high - nick, low), (high, low + nick), (high, 0.55),
            (high, high - nick), (high - nick, high), (0.45, high), (low + nick, high),
            (low, high - nick), (low, 0.5), (low, low + nick),
        ]  # fmt: skip
        return placed(np.array(corners) + rng.normal(0, 0.008, (len(corners), 2)))

    w, h = sheet.w, sheet.h
    paste = filled([square(_FRAME)], w=w, h=h) - filled([square(_FRAME + _THICK)], w=w, h=h)
    paste += filled([placed(shape) for shape in _figure(figure)], w=w, h=h)
    if figure == "leaf":
        vein = [(0.485, 0.24), (0.515, 0.24), (0.51, 0.80), (0.49, 0.80)]
        paste -= filled([placed(vein)], w=w, h=h)
    y, x = np.mgrid[0:h, 0:w].astype(np.float32) / (side_px * sheet.scale)
    x, y = x - at[0] / side_px, y - at[1] / side_px
    # Pressed harder down one side, starved at the far corner, and one speck of the stone missing.
    firm = np.clip(1.02 - 0.34 * x - 0.16 * y, 0.45, 1.0)
    missed = ramp(sheet.fine + 0.5 * sheet.gran + 0.16 * x, 0.96, 1.20)
    chip = 1 - ramp(np.hypot(x - 0.93, (y - 0.31) * 0.7), 0.07, 0.04)
    return np.clip(paste, 0, 1) * firm * (1 - 0.85 * missed) * chip


def _figure(figure: Figure) -> list[np.ndarray]:
    """The closed shapes of a seal's figure."""
    if figure == "leaf":
        right = np.array(_LEAF)
        left = right[::-1] * (-1, 1) + (0.98, 0.02)
        return [np.concatenate([right, left])]
    ridge = np.array(_PEAKS)
    return [np.concatenate([ridge, [(0.90, 0.84)]])]
