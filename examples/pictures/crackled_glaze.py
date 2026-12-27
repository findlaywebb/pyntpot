"""Crackled glaze: a dish of celadon, crossed by wide dark cracks and fine gold ones.

A glaze that shrinks more than its clay cracks once, and goes on cracking for years. A new crack runs across the
largest piece left, square to its long way, and stops at the first old one it meets, so the cracks end in a T
and never cross. That is all the pattern here is: one piece cut in two, three hundred times over. The first
cracks are wide and are stained dark, and the late ones are fine and take the colour of tea. Each piece is a
pool of its own, filled and left to dry. One was still wet when the dark went into its cracks, and drank it.

It takes `size=`, the picture's width in pixels. Run it with
`uv run python examples/pictures/crackled_glaze.py out/`; it writes `out/crackled-glaze.png`.
"""

import dataclasses
from pathlib import Path

import numpy as np
from painting_kit import paint_from_command
from wet_kit import BOARD, Easel, Paper

from pyntpot.ink import blurred, ramp

#: The picture's width in pixels, and its paper.
SIZE = 2400
PAPER = Paper(full=SIZE, tall=1.0, kind="cold", tint="#efe6d2")
SEED = 1279
#: The dish's middle, the reach of its petals and of its well, and how deep the notch between two petals goes.
MIDDLE, REACH, WELL, NOTCH = (0.485, 0.505), 0.452, 0.300, 0.030
#: How many cracks were wide enough to stain dark, and how many came after them.
DARK, LATE = 30, 330
#: How many of the first cracks always cross the largest piece, and how often a later one does.
WHOLE, OFTEN = 6, 0.75
#: How far a crack strays from square, in radians, but for one across a piece this much of the sheet high.
STRAY, WIDE = 0.13, 0.9
#: Half the width of the first cracks, of the last dark ones and of a late one, in shares of the picture's.
WIDEST, NARROWER, FINE = 0.0030, 0.0016, 0.00085
#: Under this much of its colour a late crack is not drawn; and the middle of an edge.
FAINTEST, HALF = 0.08, 0.5
#: How far past the edge of the dish the cracks are drawn, so that they reach it.
PAST = 0.02
#: A place in the piece that was still wet when the dark went on.
STILL_WET = (0.335, 0.630)


@dataclasses.dataclass(frozen=True)
class Dish:
    """The dish from above: how far each place is inside its edge, and outside its well."""

    inside: np.ndarray
    beyond_well: np.ndarray

    @classmethod
    def of(cls, easel: Easel) -> "Dish":
        """A dish of six petals."""
        x, y = easel.x - MIDDLE[0], easel.y - MIDDLE[1]
        notch = 1 - np.abs(np.sin(3 * (np.arctan2(y, x) + 0.21))) ** 0.55
        away = np.hypot(x, y * 1.015)
        inside = REACH - NOTCH * notch - away + 0.0025 * easel.clouds(5)
        return cls(inside, away - WELL + 0.4 * NOTCH * notch + 0.0025 * easel.clouds(6))


@dataclasses.dataclass
class Cracks:
    """Every crack so far. `dark` and `late` are how far each place is from the nearest, in half widths of it."""

    piece: np.ndarray
    dark: np.ndarray
    late: np.ndarray

    def cut(self, easel: Easel, rng: np.random.Generator) -> np.ndarray:
        """Crack the glaze until it is done, and return the pieces that the dark cracks alone leave."""
        bends = [easel.clouds(across, 2) for across in (3, 7, 26)]
        sizes = {0: int((self.piece == 0).sum())}
        pieces = self.piece
        for nth in range(DARK + LATE):
            order = sorted(sizes, key=lambda one: sizes[one])
            old = order[-1 if nth < WHOLE or rng.random() < OFTEN else -min(5, len(order))]
            box = _box(self.piece == old)
            where = self.piece[box] == old
            across = _across((easel.x[box], easel.y[box]), where, rng, [one[box] for one in bends])
            new, beyond = len(sizes), where & (across > 0)
            self.piece[box][beyond] = new
            sizes[new] = int(beyond.sum())
            sizes[old] -= sizes[new]
            if nth < DARK:
                near, half = self.dark, WIDEST - (WIDEST - NARROWER) * min(nth / 12, 1)
            else:
                near, half = self.late, FINE * rng.uniform(0.65, 1.35)
            near[box][where] = np.minimum(near[box][where], np.abs(across[where]) / half)
            if nth == DARK - 1:
                pieces = self.piece.copy()
        return pieces


def _box(where: np.ndarray) -> tuple[slice, slice]:
    """The part of the board a piece lies in, and a cell more all round."""
    down, across = np.flatnonzero(where.any(1)), np.flatnonzero(where.any(0))
    return (
        slice(max(int(down[0]) - 1, 0), int(down[-1]) + 2),
        slice(max(int(across[0]) - 1, 0), int(across[-1]) + 2),
    )


def _across(
    grid: tuple[np.ndarray, np.ndarray],
    where: np.ndarray,
    rng: np.random.Generator,
    bends: list[np.ndarray],
) -> np.ndarray:
    """How far each place is from a crack that runs across a piece, square to its long way; under 0 on one side."""
    x, y = grid[0][where], grid[1][where]
    x0, y0 = float(x.mean()), float(y.mean())
    x, y = x - x0, y - y0
    way = 0.5 * np.arctan2(2 * (x * y).mean(), (x * x).mean() - (y * y).mean())
    # The first crack has no way to follow, and the others are nearly true to theirs.
    way += rng.normal(0, STRAY if np.ptp(y) < WIDE else 4 * STRAY)
    size = float(np.sqrt((x * x + y * y).mean()))
    off, side = rng.normal(0, 0.28) * size, rng.choice([-1, 1])
    bow = min(1, 0.12 / size) * size * (0.10 * side * bends[0] + 0.05 * bends[1])
    level = (grid[0] - x0) * np.cos(way) + (grid[1] - y0) * np.sin(way) - off
    level = level + bow + min(0.0022, 0.03 * size) * bends[2]
    steep = np.hypot(*np.gradient(level)) * BOARD
    return level / np.clip(steep, 0.6, None)


def _glazed(easel: Easel, dish: Dish, dark: np.ndarray, tone: np.ndarray) -> np.ndarray:
    """Pour the glaze, a pool to each piece, thin on the lip, and return how much of a full one lies at each place."""
    x, y, inside = easel.x, easel.y, dish.inside
    pools = easel.edged(np.minimum(inside, (dark - 0.95) * NARROWER))
    deep = 0.6 * np.exp(-np.clip(inside - 0.016, 0, None) / 0.022)
    deep += 0.5 * np.exp(-((np.hypot(x - 0.45, y - 0.60) / 0.17) ** 2))
    lip = ramp(0.011 + 0.003 * easel.clouds(9) - inside, 0, 0.007)
    full = tone * (1 - 0.85 * lip)
    wash = easel.wash(tilt=(0.02, 0.05))
    celadon = {
        "cerulean": 0.12 * full * (1 + deep),
        "yellow_ochre": 0.17 * full * (1 + 0.45 * deep),
        "paynes_grey": 0.05 * full * (1 + 1.3 * deep),
        "burnt_sienna": 0.34 * lip,
    }
    easel.fill(wash, pools, celadon, water=1.4)
    easel.layers += wash.dry()
    return 1 - lip


def _shaded(easel: Easel, dish: Dish) -> None:
    """The step down into the well: a crisp edge that is let go into clean water, darker on the side away from the light."""
    x, y, beyond = easel.x, easel.y, dish.beyond_well
    turned = np.arctan2(y - MIDDLE[1], x - MIDDLE[0])
    side = 0.62 + 0.38 * np.cos(turned + 2.3) + 0.08 * easel.clouds(4)
    step = np.exp(beyond / 0.026) * np.clip(side, 0.15, 1)
    wash = easel.wash(seed=1)
    shade = {"paynes_grey": 0.13 * step, "sap_green": 0.13 * step, "cerulean": 0.05 * step}
    easel.fill(wash, easel.edged(-beyond), shade, water=0.9)
    easel.layers += wash.dry()


def _stained(easel: Easel, dish: Dish, cracks: Cracks, glaze: np.ndarray, wet: np.ndarray) -> None:
    """Draw the tea colour into the late cracks and the dark into the first, and let one wet piece drink of both."""
    inside = easel.edged(dish.inside)
    drunk = ramp(easel.clouds(11) + 0.8 * easel.clouds(4), -0.5, 1.1)
    drunk *= ramp(8.5 - cracks.dark, 0, 7)
    # The late cracks sink away in the middle pieces.
    faint = ramp(easel.clouds(3.5), -1.5, -0.6) * glaze
    late = np.minimum(easel.edged((1.2 - cracks.late) * FINE), inside)
    late *= easel.carried(faint) > FAINTEST
    tea = {"raw_sienna": 0.55 * faint, "burnt_sienna": 0.16 * faint}
    pool = easel.edged(np.minimum(blurred(wet, 2) - HALF, (cracks.dark - HALF) * NARROWER))

    wash = easel.wash(seed=2)
    easel.fill(wash, late * (1 - pool), tea, water=0.45)
    easel.layers += wash.dry()
    wash = easel.wash(masked=1 - pool, seed=3)
    easel.fill(wash, pool, {}, water=0.9)
    easel.fill(wash, pool, {"indigo": 0.8 * drunk, "burnt_sienna": 0.36 * drunk}, water=0.3)
    easel.fill(wash, late * pool, tea, water=0.45)
    easel.layers += wash.dry()
    wash = easel.wash(seed=4)
    dark = np.minimum(easel.edged((1.1 - cracks.dark) * NARROWER), inside)
    easel.fill(wash, dark, {"indigo": 0.85, "burnt_sienna": 0.42}, water=0.4)
    easel.layers += wash.dry()


def main(out_dir: Path, size: int = SIZE) -> Path:
    """Paint the dish into `out_dir`.

    Args:
        out_dir: The directory the image is written into.
        size: The picture's width in pixels.

    Returns:
        The path of the image, `crackled-glaze.png`.
    """
    easel, rng = Easel.of(PAPER, size, seed=SEED), np.random.default_rng(21)
    dish = Dish.of(easel)
    far = np.full(easel.x.shape, 9, np.float32)
    cracks = Cracks(np.where(dish.inside + PAST > 0, 0, -1), far, far.copy())
    pieces = cracks.cut(easel, rng)
    tone = rng.uniform(0.78, 1.16, DARK + 2)[pieces + 1] * (1 + 0.10 * easel.clouds(3))
    cracks.dark /= np.clip(1 + 0.22 * easel.clouds(8), 0.6, 1.7)
    glaze = _glazed(easel, dish, cracks.dark, tone)
    _shaded(easel, dish)
    at = tuple(round(share * BOARD) for share in reversed(STILL_WET))
    _stained(easel, dish, cracks, glaze, (pieces == pieces[at]).astype(np.float32))
    return easel.write(out_dir / "crackled-glaze.png")


if __name__ == "__main__":
    paint_from_command(main, __doc__ or "", SIZE)
