"""How much of all household wealth in the United States Black households hold, 1989 to 2026, in Du Bois's manner.

W. E. B. Du Bois and his students drew what Black Georgians owned for the Paris exhibition of 1900. This takes up
their subject with the Federal Reserve's figures. The whole field is all the wealth there is, at every date, and
the band along its foot is the part Black households hold. The field stands for nine times as many dollars at its
right as at its left; the band is as thin at one end as at the other.

`pyntpot.charts` lays the two colours and rules the years; the capitals and the worn board are the kit's. It takes
`size=`, the picture's width in pixels. Run it with
`uv run python examples/pictures/wealth_by_race.py out/`; it writes `out/wealth-by-race.png`.
"""

import json
from pathlib import Path

from data_by_hand_kit import Plate
from du_bois_kit import BOARD, GOLD, HEIGHT, LARGER, SIZE, Board
from painting_kit import paint_from_command

from pyntpot.charts import GOUACHE, Chart, Linear, MapLines, MapShapes, Panel, chart_layers

DATA = Path(__file__).parent / "data" / "modern" / "wealth-by-race.json"
SEED = 1989
#: The field, in the picture's pixels: left, top, right, foot.
FIELD = (320.0, 600.0, 1920.0, 2400.0)
#: The years that are figured, each at the end of its September.
YEARS = (1989, 1995, 2000, 2005, 2010, 2015, 2020, 2026)
#: The band's black.
BLACK = "#24201e"
#: How far over the band the figures stand, how high they are, and how much paper is over them, in the picture's pixels.
OVER, HIGH, CLEAR = 20.0, 40.0, 24.0
#: The rows that name the field, each with how wide it is, and where the first stands, in the scan's pixels.
NAMES, FIRST, LEADING = (("WHITE, HISPANIC", 236), ("AND OTHER HOUSEHOLDS", 318)), 505.0, 31.0
#: Whose figures they are, as the Board asks to be cited: each row, and how wide it is, in the scan's pixels.
SOURCE = (
    ("SOURCE: BOARD OF GOVERNORS OF THE FEDERAL RESERVE SYSTEM,", 440),
    ("DISTRIBUTIONAL FINANCIAL ACCOUNTS.", 262),
)
#: The year under which the band is named, where it is widest, and how wide its name is.
THERE, BROAD = 2014.6, 236.0


def main(out_dir: Path, size: int = SIZE) -> Path:
    """Draw the share of wealth into `out_dir`.

    Args:
        out_dir: The directory the image is written into.
        size: The picture's width in pixels.

    Returns:
        The path of the image, `wealth-by-race.png`.
    """
    table = json.loads(DATA.read_text(encoding="utf-8"))
    dates = [int(quarter[:4]) + int(quarter[-1]) / 4 for quarter in table["quarter"]]
    held, whole = table["net_worth"]["Black"], table["net_worth"]["total_billions"]
    panel = Panel(FIELD, Linear(dates[0], dates[-1]), Linear(0, 100))
    marks = [year + 0.75 for year in YEARS]
    parts = [held[dates.index(mark)] for mark in marks]
    tall = 100 / (FIELD[3] - FIELD[1])
    band = [(dates[0], 0), *zip(dates, held, strict=True), (dates[-1], 0)]
    rest = [(dates[0], 100), *zip(dates, held, strict=True), (dates[-1], 100)]
    # Each year's line stops for the names of the field, and over the figure at the band.
    _, high = panel.read([(0, (FIRST - 32) * LARGER), (0, (FIRST + 45) * LARGER)])
    lines = []
    for mark, part in zip(marks[1:-1], parts[1:-1], strict=True):
        foot = part + (OVER + HIGH + CLEAR) * tall
        reach = abs(panel.at(mark, 0)[0][0] - SIZE / 2) < 185 * LARGER
        stops = [100, *high, foot] if reach else [100, foot]
        lines += [[(mark, a), (mark, b)] for a, b in zip(stops[::2], stops[1::2], strict=True)]
    chart = Chart(
        (SIZE, HEIGHT),
        [
            MapShapes(panel, [rest], colour=GOLD, pen="fine"),
            MapShapes(panel, [band], colour=BLACK, pen="fine"),
            MapLines(panel, lines, pen="fine"),
        ],
        manner=GOUACHE,
    )
    layers = chart_layers(chart, scale=size / SIZE, seed=SEED)
    board = Board(Plate(layers.sheet, layers.style, layers.composited(), layers.paper), SEED)
    board = lettered(board, panel, list(zip(marks, parts, strict=True)))
    totals = [whole[dates.index(mark)] / 1000 for mark in marks]
    for mark, total in zip(marks, totals, strict=True):
        x, _ = panel.at(mark, 0)[0] / LARGER
        board = board.label(f"{total:.0f}", [(x, FIELD[3] / LARGER + 19)], 12.5, pen=2.6)
    return board.signed(
        [
            "In the manner of the plates W. E. B. Du Bois and his students at Atlanta drew for Paris in 1900"
        ],
        out_dir / "wealth-by-race.png",
    )


def lettered(board: Board, panel: Panel, figures: list[tuple[float, float]]) -> Board:
    """The title, the names of the two parts, the years, and what part the band is at each of them."""
    middle = SIZE / 2 / LARGER
    board = board.title("PROPORTION OF ALL HOUSEHOLD WEALTH HELD BY", (middle, 104), 640)
    board = board.title("BLACK HOUSEHOLDS IN THE UNITED STATES.", (middle, 135), 575)
    for n, (name, wide) in enumerate(NAMES):
        board = board.heavy(name, (middle, FIRST + n * LEADING), wide)
    foot = panel.at(THERE, 1.15)[0] / LARGER
    board = board.heavy("BLACK HOUSEHOLDS", (foot[0], foot[1]), BROAD, high=42, hue=BOARD)
    for n, (date, part) in enumerate(figures):
        x, y = panel.at(date, part)[0] / LARGER
        board = board.heavy(f"{int(date)}", (x, FIELD[1] / LARGER - 8), 50, high=42)
        # The first and the last stand outside the field, and the rest on the band.
        aside = {0: -34.0, len(figures) - 1: 34.0}.get(n, 0.0)
        above = -OVER / LARGER if aside == 0 else HIGH / 2 / LARGER
        board = board.percent(f"{part:.1f}", (x + aside, y + above), HIGH)
    under = [(middle, FIELD[3] / LARGER + 41)]
    words = "THE WEALTH OF ALL HOUSEHOLDS, IN TRILLIONS OF DOLLARS OF THE DAY"
    board = board.label(words, under, 10.5, span=530, pen=2.2)
    for n, (row, wide) in enumerate(SOURCE):
        board = board.label(row, [(middle, 936 + 15 * n)], 9, span=wide, pen=2.0)
    return board


if __name__ == "__main__":
    paint_from_command(main, __doc__, SIZE)
