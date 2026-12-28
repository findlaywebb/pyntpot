"""How-to: a map of countries coloured by a number, from a table of names and figures in three steps.

The table is `electricity-in-europe.csv`: how many grams of carbon dioxide, and of other gases as so much of it, go with
each kilowatt-hour of electricity that a country made in 2024. It is from Ember's Yearly Electricity Data, the release of
December 2026, to the nearest gram: https://ember-energy.org/data/yearly-electricity-data/, CC BY 4.0. `STEPS` is the
guide's steps, one list of parts each; a map is the parts of a step and of all those before it.

It writes one file into the directory it is given, `map.png`. `--step 2` stops after the second step, and
`--manner lithograph` prints the map from stone. The seed is fixed.

Run it with:

    uv run python examples/how_to_numbers_on_a_map.py out/
"""

import argparse
import csv
from pathlib import Path

from pyntpot import atlas, charts
from pyntpot.ink import save_image

with (Path(__file__).parent / "electricity-in-europe.csv").open(encoding="utf-8") as file:
    TABLE = {row["Country"]: float(row["Grams"]) for row in csv.DictReader(file)}
MANNERS = {"engraving": charts.COPPER_ENGRAVING, "lithograph": charts.LITHOGRAPH}

europe = atlas.MapPanel.between((40, 130, 1160, 1230), lngs=(-10.5, 40), lats=(35.5, 70.5))
grams = atlas.Shaded(
    europe,
    list(TABLE),
    list(TABLE.values()),
    steps=(50, 100, 200, 400),
    colours=("#efe6c8", "#e6ca86", "#d8a05e", "#c17652", "#a3594f"),
    among=("Europe", "Turkey", "Cyprus"),
)
SHADED = [grams, atlas.Land(europe), atlas.Graticule(europe, 10)]

figures = {country: f"{each:.0f}" for country, each in TABLE.items()}
FIGURES = [atlas.Names(europe, list(TABLE), called=figures)]

KEY = [atlas.StepsKey(grams, "Grams to a kilowatt-hour", (62, 380))]
TITLE = "The Carbon in Europe's Electricity"
CREDIT = "Data: Ember, Yearly Electricity Data, 2026, CC BY 4.0. Figures are for 2024."

STEPS = [SHADED, FIGURES, KEY]


def chart(step: int = len(STEPS), manner: str = "engraving") -> charts.Chart:
    """The map after a step, in one of two manners."""
    done = step == len(STEPS)
    return charts.Chart(
        size=(1200, 1340),
        parts=[part for parts in STEPS[:step] for part in parts],
        title=TITLE if done else "",
        credit=CREDIT if done else "",
        manner=MANNERS[manner],
    )


def main(out_dir: Path, step: int = len(STEPS), manner: str = "engraving") -> Path:
    """Paint the map after a step into `out_dir` as `map.png`, and return its path."""
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / "map.png"
    save_image(charts.paint_chart(chart(step, manner), seed=1855), path, seed=1855)
    return path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Paint a map of countries from a table of figures."
    )
    parser.add_argument("out_dir", type=Path, help="the directory to write the image into")
    parser.add_argument(
        "--step", type=int, default=len(STEPS), help="the step to stop after, from 1"
    )
    parser.add_argument(
        "--manner", choices=MANNERS, default="engraving", help="what it is made with"
    )
    given = parser.parse_args()
    main(given.out_dir, given.step, given.manner)
