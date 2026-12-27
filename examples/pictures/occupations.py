"""The occupations of Black and white workers in Georgia, after a plate W. E. B. Du Bois showed in Paris in 1900.

Two fans open from one point, one up and one down, and a per cent is the same angle in both. The colour is
laid from the point outwards, so the strokes crowd together there and it is darkest. The outline is one thin line,
and the colour misses it by a hair.

It takes `size=`, the picture's width in pixels. Run it with
`uv run python examples/pictures/occupations.py out/`; it writes `out/occupations.png`.
"""

from pathlib import Path

import numpy as np
from du_bois_kit import BLUE, BROWN, CRIMSON, GOLD, LARGER, PALE, SIZE, Board, rows_of
from painting_kit import paint_from_command

PLATE = 27
#: The point both fans open from, and how far they reach, in the scan's pixels.
POINT, REACH = (402.0, 510.0), 368.0
#: How many degrees a per cent is, and where each fan starts, clockwise from the right.
DEGREES, UPPER, LOWER = 1.12, 214.0, 34.0
#: Each occupation's colour, in the order they stand in both fans.
HUES = {
    "Agriculture, Fisheries and Mining": CRIMSON,
    "Domestic and Personal Service": GOLD,
    "Manufacturing and Mechanical Industries": BLUE,
    "Trade and Transportation": PALE,
    "Professions": BROWN,
}
#: How a share is lettered in a wedge of at least so many degrees: how far out, and how high. The thinnest wedge has no
#: room, so its figure stands outside the arc.
FIGURES = ((20.0, 0.78, 10.5), (5.0, 0.92, 9.0), (2.0, 0.93, 8.5), (0.0, 1.055, 8.5))
#: The key: each colour's disc, and its words with the middle of each line and how wide it is.
KEY = (
    (
        CRIMSON,
        (98, 468),
        (("AGRICULTURE, FISHERIES", 197, 464, 143), ("AND MINING.", 211, 479, 69)),
    ),
    (
        BLUE,
        (98, 555),
        (("MANUFACTURING AND", 193, 552, 136), ("MECHANICAL INDUSTRIES.", 196, 567, 141)),
    ),
    (GOLD, (709, 419), (("DOMESTIC AND", 615, 415, 92), ("PERSONAL SERVICE.", 620, 430, 128))),
    (BROWN, (709, 510), (("PROFESSIONS.", 640, 513, 90),)),
    (PALE, (709, 600), (("TRADE AND", 627, 595, 72), ("TRANSPORTATION.", 630, 611, 112))),
)


def fan(board: Board, group: str, start: float) -> Board:
    """One group's fan, clockwise from an angle, with each share lettered in its wedge."""
    shares = {what: share for (who, what), share in rows_of(PLATE) if who == group}
    angles, far = board.around(POINT)
    x, y = POINT
    figures = []
    for what, hue in HUES.items():
        wide = shares[what] * DEGREES
        t = np.radians(np.linspace(start, start + wide, max(round(wide), 1) * 2 + 1))
        arc = np.stack([x + REACH * np.cos(t), y + REACH * np.sin(t)], 1)
        across = np.radians((angles - start + 90) % 360) * 0.6 * REACH * LARGER
        board = board.shape(np.concatenate([[POINT], arc]), hue, (across, far), 30)
        out, high = next((out, high) for least, out, high in FIGURES if wide >= least)
        middle = np.radians(start + wide / 2)
        at = (x + out * REACH * np.cos(middle), y + out * REACH * np.sin(middle) + high / 2)
        figures.append((f"{shares[what]:g}%", at, high))
        start += wide
    for text, at, high in figures:
        board = board.label(text, [at], high, pen=2.7)
    return board


def key(board: Board) -> Board:
    """The five discs and what they stand for."""
    turn = np.radians(np.arange(0, 360, 6))
    for hue, middle, lines in KEY:
        disc = np.stack([middle[0] + 18 * np.cos(turn), middle[1] + 18 * np.sin(turn)], 1)
        angles, far = board.around(middle)
        down, right = far * np.sin(np.radians(angles)), far * np.cos(np.radians(angles))
        board = board.shape(disc, hue, (right + 0.3 * down, down + 3000), 17)
        for text, x, y, span in lines:
            board = board.label(text, [(x, y)], 9.0, span=span)
    return board


def main(out_dir: Path, size: int = SIZE) -> Path:
    """Draw the occupations into `out_dir`.

    Args:
        out_dir: The directory the image is written into.
        size: The picture's width in pixels.

    Returns:
        The path of the image, `occupations.png`.
    """
    board = Board.blank(size, seed=1900)
    x, y = POINT
    board = board.pencil([[(x, 110), (x, 905)], [(120, y), (565, y)]])
    board = fan(fan(board, "Black", UPPER), "White", LOWER)
    board = board.title("OCCUPATIONS OF BLACK AND WHITE WORKERS IN GEORGIA.", (400, 62), 700)
    board = board.label("BLACK WORKERS.", [(x, 135)], 13, span=140)
    board = board.label("WHITE WORKERS.", [(x, 900)], 13, span=140)
    return key(board).finish(PLATE, out_dir / "occupations.png")


if __name__ == "__main__":
    paint_from_command(main, __doc__ or "", SIZE)
