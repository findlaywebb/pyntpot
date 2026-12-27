"""How-to: a chart that looks engraved, from a table of figures.

William Playfair's plate of the price of wheat and the wages of a mechanic, 1565 to 1821, from the same table as the
gallery's `wheat_and_wages`, which is drawn line by line. Here every line, bar and word is a part from `pyntpot.charts`.

It writes one file into the directory it is given, `wheat.png`. The seed is fixed.

Run it with:

    uv run python examples/wheat_from_a_table.py out/ --scale 0.5
"""

import argparse
import json
from pathlib import Path

from pyntpot import charts
from pyntpot.ink import save_image

TABLE = Path(__file__).parent / "pictures" / "data" / "history" / "playfair.json"
SEED = 1821


def chart() -> charts.Chart:
    """The whole plate: its measures, and what is on them."""
    held = json.loads(TABLE.read_text())
    table, kings = held["wheat"], held["monarchs"]

    years, shillings = charts.Linear(1565, 1825), charts.Linear(0, 100)
    plate = charts.Panel((222, 392, 2886, 1620), across=years, up=shillings)
    strip = charts.Panel((222, 200, 2886, 324), across=years)

    strong = (years.every(50), shillings.every(10))
    wages = charts.Curve(plate, table["Year"], table["Wages"], colour="#b3243c")
    parts = [
        charts.Frame((182, 168, 3018, 1652)),
        charts.Grid(plate, across=years.every(5), up=shillings.every(5), strong=strong),
        charts.Bars(plate, table["Year"], table["Wheat"], foot=wages, colour="#e0a838"),
        charts.Between(wages, 0, "#4f86a0"),
        wages,
        charts.Spans(strip, kings["name"], kings["start"], kings["end"]),
        charts.Axis(plate, "foot", years.every(10), years.every(50), gap_px=50, ruled=False),
        charts.Axis(
            plate, "right", shillings.every(5), shillings.every(10), "Shillings.", ruled=False
        ),
        charts.Title(
            "Chart\nshewing at one view\nthe Price of Wheat & Wages of Labour\nfrom the Year 1565 to 1821",
            (1232, 466),
        ),
    ]
    return charts.Chart(
        size=(3200, 1980),
        parts=parts,
        note="The Bars are the Price of a Quarter of Wheat, in Shillings; "
        "the Red Line, the Wages of a good Mechanic by the Week.",
        manner=charts.COPPER_ENGRAVING,
    )


def main(out_dir: Path, scale: float = 1.0) -> Path:
    """Paint the plate into `out_dir` as `wheat.png`, at a share of its full size, and return its path."""
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / "wheat.png"
    save_image(charts.paint_chart(chart(), scale=scale, seed=SEED), path, seed=SEED)
    return path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Paint Playfair's plate of wheat from its table.")
    parser.add_argument("out_dir", type=Path, help="the directory to write the image into")
    parser.add_argument("--scale", type=float, default=1.0, help="a share of the full size")
    given = parser.parse_args()
    main(given.out_dir, given.scale)
