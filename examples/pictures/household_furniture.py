"""What household and kitchen furniture was worth in Black homes in Georgia, after a plate Du Bois showed in 1900.

Six bars begin on one line and are as long as the dollars, but the board is not as wide as the longest of them, so they are
wound up. Each is a run of half circles on two centres in turn, the way a draughtsman makes a spiral with a pair of
compasses. The colour is brushed along the bar.

It takes `size=`, the picture's width in pixels. Run it with
`uv run python examples/pictures/household_furniture.py out/`; it writes `out/household-furniture.png`.
"""

import itertools
import math
from pathlib import Path

import numpy as np
from du_bois_kit import BLUE, BROWN, CRIMSON, GOLD, PALE, PINK, SIZE, Board, rows_of
from painting_kit import paint_from_command

PLATE = 25
#: The centre of the half circles on the left. Those on the right are centred `SHIFT` higher. In the scan's pixels.
CENTRE, SHIFT = (402.0, 545.0), 36.0
#: The first half circle of the longest way round, how far each bar is inside the last, and how wide it is.
OUTER, STEP, WIDE = 314.0, 13.3, 13.0
#: How long a dollar is, in the scan's pixels.
DOLLAR = 1.641e-3
#: For each year: where its dash ends, where its sign stands and what it is, and where its dollars start.
COLUMNS = (
    (322, 335, "$", 344),
    (299, 307, "$", 315),
    (299, 306, '"', 326),
    (299, 306, '"', 323),
    (299, 306, '"', 316),
    (299, 306, '"', 315),
)
HUES = (PINK, BLUE, BROWN, GOLD, PALE, CRIMSON)


def wound(radius: float, long: float) -> np.ndarray:
    """The middle line of a bar so long, from the top and clockwise, each half circle smaller than the last."""
    x, y = CENTRE
    line, start = [], -90.0
    for half in itertools.count():
        middle = y - SHIFT if half % 2 == 0 else y
        turn = min(180.0, math.degrees(long / radius))
        t = np.radians(np.linspace(start, start + turn, max(int(turn / 1.5), 2)))
        line.append(np.stack([x + radius * np.cos(t), middle + radius * np.sin(t)], 1)[half > 0 :])
        long -= math.radians(turn) * radius
        if long <= 0:
            break
        radius, start = radius - SHIFT, start + 180
    return np.concatenate(line)


def main(out_dir: Path, size: int = SIZE) -> Path:
    """Draw the value of the furniture into `out_dir`.

    Args:
        out_dir: The directory the image is written into.
        size: The picture's width in pixels.

    Returns:
        The path of the image, `household-furniture.png`.
    """
    board = Board.blank(size, seed=1899)
    x, y = CENTRE
    board = board.pencil(
        [
            [(x, y - SHIFT - OUTER - 30), (x, y + 320)],
            [(90, y), (720, y)],
            [(330, y - SHIFT), (470, y - SHIFT)],
        ]
    )
    for n, (((year,), dollars), hue) in enumerate(zip(rows_of(PLATE), HUES, strict=True)):
        radius = OUTER - n * STEP
        board = board.ribbon(wound(radius, dollars * DOLLAR), WIDE, hue)
        foot, words = y - SHIFT - radius + 4.7, f"{dollars:,.0f}"
        dash, mark, sign, starts = COLUMNS[n]
        board = board.label(year, [(257, foot)], 9.4, span=34)
        board = board.rule([(279, foot - 4.6), (dash, foot - 4.6)]).label(sign, [(mark, foot)], 9.4)
        board = board.label(words, [((starts + 384) / 2, foot)], 9.4, span=384 - starts)
    board = board.title("ASSESSED VALUE OF HOUSEHOLD AND KITCHEN FURNITURE", (400, 60), 712)
    board = board.title("OWNED BY BLACK GEORGIANS.", (402, 88), 332)
    return board.finish(PLATE, out_dir / "household-furniture.png")


if __name__ == "__main__":
    paint_from_command(main, __doc__ or "", SIZE)
