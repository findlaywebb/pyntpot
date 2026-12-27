"""What the pictures printed from blocks share: a sheet to print on, and shapes to cut.

`Press` is a sheet of paper in a printer's hands. Shapes go in as points at the picture's full size, `cut`
makes a block of them, and `pull` prints one in a colour, each with a register of its own. `finish` lays the
colours over one another in the order they were pulled and presses the paper. `Drawing` is the drawing the
blocks are cut from, where a thing laid later hides what is behind it, line and colour both. `along` and `ribbon` make the
shapes: a smooth line through a few places, and a line with a width that changes.

It is a helper, not a picture. A picture copied elsewhere needs it and `painting_kit.py`.
"""

from collections.abc import Sequence
from itertools import pairwise

import numpy as np
from painting_kit import Page, layer
from PIL import Image, ImageDraw

from pyntpot.ink import (
    Impression,
    PigmentLayer,
    bokashi,
    cut_block,
    emboss,
    filled,
    print_block,
    wood_grain,
)

#: The most a block lands from its mark, across and down, in full-size pixels.
_REGISTER = 2.6


#: How many times the sheet's size a drawing is made at, for a smooth edge.
_FINE = 2


class Drawing:
    """What the blocks are cut from: a mask for each colour, and one of line.

    Colours are printed clear over one another, so a thing in front has to be cut out of every block behind it.
    """

    def __init__(self, page: Page, colours: Sequence[str], *, seed: int) -> None:
        """Begin one, with a block for each of these names; `"bare"` is paper and needs none."""
        self._size = page.sheet.w, page.sheet.h
        self._scale = page.sheet.scale * _FINE
        self._blocks = {
            name: Image.new("L", (self._size[0] * _FINE, self._size[1] * _FINE))
            for name in (*colours, "key")
        }
        self._pens = {name: ImageDraw.Draw(block) for name, block in self._blocks.items()}
        self._rng = np.random.default_rng([seed, 11])

    def lay(self, colour: str, outline: np.ndarray, *, line: float = 2.8) -> None:
        """Lay a closed shape over what is there, in one colour, with a line round it unless that is 0."""
        shape = self._points(outline)
        for name, pen in self._pens.items():
            pen.polygon(shape, fill=255 if name == colour else 0)
        if line:
            self.score(np.concatenate([outline, outline[:1]]), wide=line)

    def score(self, line: np.ndarray, *, wide: float = 3.0) -> None:
        """Draw a line that swells and thins a little from point to point."""
        line = np.asarray(line, float)
        width = wide * self._rng.uniform(0.7, 1.3, len(line))
        pen = self._pens["key"]
        for one, two, w1, w2 in zip(line[:-1], line[1:], width[:-1], width[1:], strict=True):
            way = two - one
            long = float(np.hypot(*way))
            if long > 0:
                aside = np.array([way[1], -way[0]]) / long / 2
                corners = [one + w1 * aside, two + w2 * aside, two - w2 * aside, one - w1 * aside]
                pen.polygon(self._points(np.array(corners)), fill=255)
        for (x, y), w in zip(line[1:-1], width[1:-1], strict=True):
            pen.polygon(self._points(oval(x, y, float(w), float(w), 6)), fill=255)

    def mask(self, colour: str) -> np.ndarray:
        """The mask of one colour, or of `"key"`."""
        small = self._blocks[colour].resize(self._size, Image.Resampling.BOX)
        return np.asarray(small, np.float32) / 255

    def _points(self, outline: np.ndarray) -> list[tuple[float, float]]:
        """Places on the page as places on the blocks."""
        return [(float(x), float(y)) for x, y in np.asarray(outline, float) * self._scale]


class Press:
    """A sheet being printed, block after block."""

    def __init__(self, page: Page, *, line_px: float, seed: int) -> None:
        """Take a sheet, and a plank whose lines are so far apart."""
        self.page, self.sheet, self.seed = page, page.sheet, seed
        self.plank = wood_grain(page.sheet, line_px=line_px, knots=2, seed=seed)
        self._pulled: list[PigmentLayer] = []
        self._rng = np.random.default_rng([seed, 7])

    def mask(self, shapes: Sequence[np.ndarray]) -> np.ndarray:
        """Where some closed shapes are, together."""
        scale = self.sheet.scale
        blank = np.zeros((self.sheet.h, self.sheet.w), np.float32)
        if not shapes:
            return blank
        return filled(
            [np.asarray(s, float) * scale for s in shapes], w=self.sheet.w, h=self.sheet.h
        )

    def cut(self, drawn: np.ndarray, finest_px: float = 1.6) -> np.ndarray:
        """A block of what is drawn."""
        return cut_block(np.clip(drawn, 0, 1).astype(np.float32), self.sheet, finest_px=finest_px)

    def wiped(self, dark: float, pale: float, low: float = 0.0) -> np.ndarray:
        """A grade from one height of the page to another, as shares of full strength."""
        scale, seed = self.sheet.scale, len(self._pulled) + 10 * self.seed
        return bokashi(self.sheet, (0, dark * scale), (0, pale * scale), low=low, seed=seed)

    def pull(
        self,
        block: np.ndarray,
        colour: str,
        tone: float | np.ndarray,
        *,
        grain: float = 0.3,
        baren: float = 0.12,
    ) -> None:
        """Print a block in a colour, not quite in register."""
        x, y = self._rng.uniform(-_REGISTER, _REGISTER, 2)
        how = Impression(
            grain=self.plank, grain_share=grain, baren=baren, fleck=0.28, shift_px=(x, y)
        )
        seed = 31 * self.seed + len(self._pulled)
        laid = print_block(block, self.sheet, tone=tone, impression=how, seed=seed)
        self._pulled.append(layer(laid, colour))

    def line(self, block: np.ndarray, colour: str, tone: float) -> None:
        """Print the key block, which the others are set to."""
        how = Impression(baren=0.0, fleck=0.22)
        laid = print_block(block, self.sheet, tone=tone, impression=how, seed=self.seed)
        self._pulled.append(layer(laid, colour))

    def finish(self, pressed: np.ndarray) -> Page:
        """The print, with the paper pressed in where the large blocks stood."""
        page = self.page.glaze(self._pulled)
        return Page(page.sheet, page.style, emboss(page.image, pressed, page.sheet, depth=0.05))


def along(places: Sequence[tuple[float, float]], count: int) -> np.ndarray:
    """A smooth line through some places, as so many points."""
    p = np.asarray(places, float)
    gone = np.concatenate([[0.0], np.cumsum(np.hypot(*np.diff(p, axis=0).T) ** 0.5)])
    ahead = np.gradient(p, gone, axis=0)
    at = np.linspace(0, gone[-1], count)
    one = np.clip(np.searchsorted(gone, at, side="right") - 1, 0, len(p) - 2)
    span = (gone[one + 1] - gone[one])[:, None]
    t = ((at - gone[one]) / span[:, 0])[:, None]
    return (
        (1 + 2 * t) * (1 - t) ** 2 * p[one]
        + t * (1 - t) ** 2 * span * ahead[one]
        + t**2 * (3 - 2 * t) * p[one + 1]
        + t**2 * (t - 1) * span * ahead[one + 1]
    )


def ribbon(line: np.ndarray, wide: np.ndarray | float) -> np.ndarray:
    """The outline of a line that is so wide at each of its points."""
    ahead = np.gradient(line, axis=0)
    left = np.stack([ahead[:, 1], -ahead[:, 0]], axis=1) / np.hypot(*ahead.T)[:, None]
    half = np.broadcast_to(np.asarray(wide, float) / 2, len(line))[:, None] * left
    return np.concatenate([line + half, (line - half)[::-1]])


def oval(x: float, y: float, wide: float, tall: float, sides: int = 14) -> np.ndarray:
    """The outline of an oval."""
    turn = np.linspace(0, 2 * np.pi, sides, endpoint=False)
    return np.stack([x + wide / 2 * np.cos(turn), y + tall / 2 * np.sin(turn)], axis=1)


def bars(edges: tuple[float, float, float, float], *, wide: float, seed: int) -> list[np.ndarray]:
    """The line round a print, as four bars that waver: `edges` are its left, top, right and bottom."""
    left, top, right, bottom = edges
    rng = np.random.default_rng([seed, 13])
    corners = [(left, top), (right, top), (right, bottom), (left, bottom), (left, top)]
    around = []
    for one, two in pairwise(np.array(corners, float)):
        t = np.linspace(-0.0005, 1.0005, 70)
        slow = np.interp(t, np.linspace(0, 1, 12), rng.normal(0, 1.0, 12))
        around.append(
            ribbon(one + t[:, None] * (two - one), wide * np.clip(1 + 0.3 * slow, 0.45, 1.6))
        )
    return around
