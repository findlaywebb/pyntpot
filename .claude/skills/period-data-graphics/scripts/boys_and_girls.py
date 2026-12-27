"""Boys and girls christened in London, 1629 to 1710, in the manner of William Playfair's charts of trade.

The one idea: there were more boys in every one of the 82 years. So it is two lines, and the space between them coloured.
The notch at 1704 is in the table and not in London: both its figures are those of 1674. It is drawn as it stands, with a note.

The figures are John Arbuthnot's, of 1710, in `examples/pictures/data/history/arbuthnot.json`. It writes
`boys-and-girls.png`, a third of the size of a print, and logs how far the painted lines are from the table.
"""

import argparse
import json
import logging
from pathlib import Path

import numpy as np

from pyntpot import charts
from pyntpot.ink import rgb, save_image

logger = logging.getLogger(__name__)

DATA = Path(__file__).parents[4] / "examples/pictures/data/history/arbuthnot.json"
SIZE, SEED = (2400, 1600), 1710
BOYS, GIRLS, MORE = "#4f86a0", "#b3243c", "#e0a838"
#: The steepest line that is read back, how like a stripe's colour its paint is, the palest that is ink,
#: and how many pixels of a proof it lies from the middle of the stripe.
STEEPEST, ALIKE, PALEST, REACH = 2, 0.4, 0.62, 4
NOTE = (
    "The yellow is how many more Boys there were than Girls: in every one of the 82 Years there were more. "
    "They are Christenings and not Births, and a Child who was not christened is not here."
)
CREDIT = "Figures of John Arbuthnot, 1710, as they are transcribed in the R package HistData."


def main(out_dir: Path, scale: float = 1 / 3) -> Path:
    """Paint it."""
    table = json.loads(DATA.read_text())
    year, boys, girls = (np.array(table[key]) for key in ("Year", "Males", "Females"))
    if not (boys > girls).all():
        raise ValueError("The title says there were more boys in every year, and there were not")
    years, christened = charts.Linear(1625, 1715), charts.Linear(0, 9000)
    plate = charts.Panel((170, 170, 2200, 1290), across=years, up=christened)
    his = charts.Curve(plate, year, boys, BOYS)
    hers = charts.Curve(plate, year, girls, GIRLS)
    parts = [
        charts.Frame(plate, room_px=24),
        charts.Grid(plate, across=years.every(5), up=christened.every(500)),
        charts.Axis(plate, "foot", at=years.every(10), gap_px=44, ruled=False),
        charts.Axis(
            plate, "right", at=christened.every(1000), name="Christened", gap_px=44, ruled=False
        ),
        charts.Between(his, hers, MORE),
        his,
        hers,
        charts.Title("Boys & Girls\nchristened in London\nfrom 1629 to 1710", (1000, 330)),
        charts.Note(plate, "Boys", (1683, 7577), off=(-70, -90), size=1.3),
        charts.Note(plate, "Girls", (1689, 7167), off=(60, 130), size=1.3),
        charts.Note(
            plate,
            "1704 has the figures of 1674\nover again, as if by a slip",
            (1704, 5738),
            off=(-60, 250),
        ),
    ]
    chart = charts.Chart(SIZE, parts, note=NOTE, credit=CREDIT)
    painted = charts.paint_chart(chart, scale=scale, seed=SEED)
    for name, line, colour, true in (("boys", his, BOYS, boys), ("girls", hers, GIRLS, girls)):
        off = np.abs(read_back(painted, line, colour) - true)
        logger.info(
            "%s: %d years of %d read, half of them within %.0f, the worst %.0f off, in %d",
            name,
            np.isfinite(off).sum(),
            len(year),
            np.nanmedian(off),
            np.nanmax(off),
            year[np.nanargmax(off)],
        )
    path = out_dir / "boys-and-girls.png"
    save_image(painted, path, seed=SEED)
    return path


def read_back(painted: np.ndarray, line: charts.Curve, colour: str) -> np.ndarray:
    """What the paint says at each value across: the middle of the ink that lies in the stripe of one colour.

    A value where the line is steep is not read, and comes back as NaN: a column of pixels says nothing there.
    """
    scale = painted.shape[1] / SIZE[0]
    places = line.on.at(line.across, np.array(line.up, np.float64))
    slopes = np.abs(np.diff(places[:, 1]) / np.diff(places[:, 0]))
    steep = np.maximum(np.append(slopes, 0), np.append(0, slopes)) > STEEPEST
    lean = np.array(rgb(colour)) - np.mean(rgb(colour))
    found = np.full(len(places), np.nan)
    for n in np.flatnonzero(~steep):
        column = painted[:, int(places[n, 0] * scale)]
        alike = (column - column.mean(1, keepdims=True)) @ lean / (lean @ lean)
        rows = np.flatnonzero(alike > ALIKE)
        if len(rows):
            near = int(np.median(rows)) + np.arange(-REACH, REACH + 1)
            ink = np.clip(PALEST - column[near].mean(1), 0, None) ** 2
            if ink.sum() > 0:
                y = ((near + 0.5) * ink).sum() / ink.sum()
                found[n] = line.on.read([(places[n, 0], y / scale)])[1][0]
    return found


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    ask = argparse.ArgumentParser()
    ask.add_argument("out_dir", type=Path)
    main(ask.parse_args().out_dir)
