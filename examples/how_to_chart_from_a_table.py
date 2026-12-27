"""How-to: a chart that looks engraved, made from a table of figures in five steps.

The table is England's trade with the East Indies, 1700 to 1780, which William Playfair engraved in 1786: a line for what
came in and a line for what went out, and the space between them in colour. `STEPS` is the guide's steps, one list of parts each;
a chart is the parts of a step and of all those before it.

It writes one file into the directory it is given, `chart.png`. `--step 2` stops after the second step, and
`--manner gouache` paints the chart as if on a drawing board. The seed is fixed.

Run it with:

    uv run python examples/how_to_chart_from_a_table.py out/
"""

import argparse
import json
from pathlib import Path

from pyntpot import charts
from pyntpot.ink import save_image

DATA = Path(__file__).parent / "pictures" / "data" / "history" / "playfair.json"
TABLE = json.loads(DATA.read_text())["east_indies"]
MANNERS = {
    "engraving": charts.COPPER_ENGRAVING,
    "lithograph": charts.LITHOGRAPH,
    "gouache": charts.GOUACHE,
}

years, pounds = charts.Linear(1700, 1780), charts.Linear(0, 2000)
plate = charts.Panel((70, 60, 850, 520), across=years, up=pounds)
RULED = [
    charts.Frame(plate, room_px=12),
    charts.Grid(plate, up=pounds.every(200)),
    charts.Axis(plate, "foot", gap_px=26),
    charts.Axis(plate, "right", pounds.every(200), gap_px=26),
]

imports = charts.Curve(
    plate, TABLE["Year"], TABLE["Imports"], "#c98f1f", name="Line of Imports", name_at=0.45
)
exports = charts.Curve(
    plate, TABLE["Year"], TABLE["Exports"], "#b3243c", name="Line of Exports", name_at=0.2
)
CURVES = [imports, exports]

AGAINST = [charts.Between(imports, exports, "#d98f8a", "#8fae7a")]

WORDS = [
    charts.Title(
        "Imports & Exports\nto and from the East Indies\nfrom 1700 to 1780", (300, 96), size=0.85
    ),
    charts.Note(plate, "The Balance\nagainst England", to=(1735, 640)),
]

NOTE = "In thousands of pounds a year."
CREDIT = "Figures read from William Playfair's plate of 1786."

STEPS = [RULED, CURVES, AGAINST, WORDS]


def chart(step: int = len(STEPS), manner: str = "engraving") -> charts.Chart:
    """The chart after a step, in one of three manners."""
    done = step == len(STEPS)
    return charts.Chart(
        size=(960, 660),
        parts=[part for parts in STEPS[:step] for part in parts],
        note=NOTE if done else "",
        credit=CREDIT if done else "",
        manner=MANNERS[manner],
    )


def main(out_dir: Path, step: int = len(STEPS), manner: str = "engraving") -> Path:
    """Paint the chart after a step into `out_dir` as `chart.png`, and return its path."""
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / "chart.png"
    save_image(charts.paint_chart(chart(step, manner), seed=1786), path, seed=1786)
    return path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Paint a chart from a table of figures.")
    parser.add_argument("out_dir", type=Path, help="the directory to write the image into")
    parser.add_argument(
        "--step", type=int, default=len(STEPS), help="the step to stop after, from 1"
    )
    parser.add_argument(
        "--manner", choices=MANNERS, default="engraving", help="what it is made with"
    )
    given = parser.parse_args()
    main(given.out_dir, given.step, given.manner)
