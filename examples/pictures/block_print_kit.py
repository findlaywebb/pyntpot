"""What the pictures printed from blocks share: a sheet to print on, and shapes to cut.

`Press` is a sheet of paper in a printer's hands. Shapes go in as points at the picture's full size, `cut`
makes a block of them, and `pull` prints one in a colour, each with a register of its own. `finish` lays the
colours over one another in the order they were pulled and presses the paper. `along` and `ribbon` make the
shapes: a smooth line through a few places, and a line with a width that changes.

It is a helper, not a picture. A picture copied elsewhere needs it and `painting_kit.py`.
"""

from collections.abc import Sequence

import numpy as np
from painting_kit import Page, layer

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
        how = Impression(grain=self.plank, grain_share=grain, baren=baren, shift_px=(x, y))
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
