"""Where Black Georgians lived in 1890, in town or in the country, after a plate W. E. B. Du Bois showed in 1900.

One ribbon at one scale: green, blue and gold for the towns, by size, and crimson for the country, which is so much
longer that it has to be rolled up. The crimson turns in on itself until it has used up its length.

It takes `size=`, the picture's width in pixels. Run it with
`uv run python examples/pictures/city_and_rural.py out/`; it writes `out/city-and-rural.png`.
"""

from pathlib import Path

import numpy as np
from du_bois_kit import BLUE, CRIMSON, GOLD, GREEN, SIZE, Board, rows_of
from painting_kit import paint_from_command

PLATE = 11
#: Where the ribbon starts, how wide it is, and how long a person is, in the scan's pixels.
START, WIDE, PERSON = (185.0, 211.0), 8.6, 3.594e-3
#: Which way each of the first three stretches runs, and the fourth until it meets the coil, in degrees clockwise from the right.
WAYS = (0.0, 135.0, 44.0)
#: Which ends of each stretch are cut off level, to sit on the next one.
ENDS = ((False, False), (True, True), (True, True), (True, False))
#: The middle of the coil, and the radius of its first turn and of its last.
COIL, FIRST, LAST = (403.0, 638.0), 121.0, 36.0


def coil(start: np.ndarray, long: float) -> np.ndarray:
    """The last stretch: straight until it touches the coil, and then round and in until its length is spent."""
    middle = np.array(COIL)
    away = start - middle
    far = float(np.hypot(*away))
    # The straight part touches the first turn on its left side.
    meets = np.arctan2(away[1], away[0]) - np.arccos(FIRST / far)
    straight = float(np.sqrt(far**2 - FIRST**2))
    pitch = np.pi * (FIRST**2 - LAST**2) / (long - straight)
    turns = (FIRST - LAST) / pitch
    t = np.linspace(0, 2 * np.pi * turns, int(turns * 160))
    radius = FIRST - pitch * t / (2 * np.pi)
    round_it = np.stack([np.cos(meets - t), np.sin(meets - t)], 1) * radius[:, None] + middle
    run = np.linspace(0, 1, 60)[:-1, None]
    return np.concatenate([start + run * (round_it[0] - start), round_it])


def main(out_dir: Path, size: int = SIZE) -> Path:
    """Draw where people lived into `out_dir`.

    Args:
        out_dir: The directory the image is written into.
        size: The picture's width in pixels.

    Returns:
        The path of the image, `city-and-rural.png`.
    """
    board = Board.blank(size, seed=1890)
    people = [number for _, number in rows_of(PLATE)]
    here = np.array(START)
    lines = []
    for number, way in zip(people, WAYS, strict=False):
        there = here + number * PERSON * np.array(
            [np.cos(np.radians(way)), np.sin(np.radians(way))]
        )
        lines.append(np.linspace(here, there, 40))
        here = there
        if not way:
            # The second strip hangs from the under side of the first, its corner under the end of it.
            here = there + np.array([-WIDE * np.sqrt(0.5), WIDE / 2])
    lines.append(coil(here, people[-1] * PERSON))
    x, y = COIL
    board = board.pencil([[(x, y - 135), (x, y + 135)], [(x - 135, y), (x + 135, y)]])
    for line, hue, level in zip(lines, (GREEN, BLUE, GOLD, CRIMSON), ENDS, strict=True):
        board = board.ribbon(line, WIDE, hue, level=level)
    words = (
        ("78,139 BLACK GEORGIANS IN CITIES", 288, 227, 200),
        ("OF OVER 10,000 INHABITANTS", 288, 238, 172),
        ("8,025", 482, 234, 30),
        ("BLACK GEORGIANS IN CITIES", 585, 227, 160),
        ("FROM 5,000 TO 10,000", 571, 238, 132),
        ("37,699", 406, 268, 44),
        ("BLACK GEORGIANS", 406, 278, 98),
        ("IN CITIES", 406, 288, 53),
        ("FROM", 406, 298, 35),
        ("2,500 TO 5,000", 406, 309, 96),
        ("734,952", x, y + 4, 43),
    )
    for text, at, foot, span in words:
        board = board.label(text, [(at, foot)], 8.0, span=span)
    t = np.radians(np.linspace(178, 2, 60))
    under = np.stack([x + 146 * np.cos(t), y + 146 * np.sin(t)], 1)
    board = board.label("BLACK GEORGIANS LIVING IN THE COUNTRY AND VILLAGES", under, 9.0, span=405)
    board = board.title("CITY AND RURAL POPULATION.", (404, 67), 392).title("1890.", (412, 94), 66)
    return board.finish(PLATE, out_dir / "city-and-rural.png")


if __name__ == "__main__":
    paint_from_command(main, __doc__ or "", SIZE)
