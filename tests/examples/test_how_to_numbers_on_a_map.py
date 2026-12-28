"""The how-to's map of figures has its table's numbers, and each of its steps adds to the one before."""

import csv
from dataclasses import replace

import numpy as np
import pytest
from PIL import Image

from support.examples import EXAMPLES_DIR, load_example, run_example

STEM = "how_to_numbers_on_a_map"
with (EXAMPLES_DIR / "electricity-in-europe.csv").open(encoding="utf-8") as file:
    TABLE = {row["Country"]: int(row["Grams"]) for row in csv.DictReader(file)}
#: The key's colours, and somewhere bare of figures, borders and the graticule in a country of each step.
STEPS = {
    "France": (0, (2.5, 45.2)),
    "Finland": (1, (27.0, 66.3)),
    "Spain": (2, (-3.5, 38.0)),
    "Germany": (3, (11.5, 49.5)),
    "Poland": (4, (17.5, 51.2)),
}


def test_each_country_has_the_colour_of_its_number(tmp_path):
    """A country of each of the five steps has, on the finished map, the colour of that step's box in the key."""
    path = run_example(STEM, tmp_path)
    example = load_example(STEM, "chart")
    europe, limits = example["europe"], (50, 100, 200, 400)
    with Image.open(path) as image:
        assert image.size == (1200, 1340)
        pixels = np.asarray(image.convert("RGB"), np.float64)

    def seen(x, y):
        """The usual colour of a few pixels."""
        return np.median(pixels[int(y) - 6 : int(y) + 7, int(x) - 6 : int(x) + 7], axis=(0, 1))

    key = [seen(84, 425 + 30 * n) for n in range(5)]
    for country, (step, (lng, lat)) in STEPS.items():
        assert np.searchsorted(limits, TABLE[country], side="right") == step
        colour = seen(*europe.at(lng, lat)[0])
        off = [np.abs(colour - each).sum() for each in key]
        assert int(np.argmin(off)) == step, country


def test_the_figures_are_the_table_s():
    """What is lettered in each country is its number, and the five with no room are small ones."""
    example = load_example(STEM, "chart")
    (names,) = example["FIGURES"]
    # The type size that a page 1,200 pixels wide has.
    manner = replace(example["chart"]().manner, type_px=17.0)
    drawn = [int(word.text) for word in names.drawn(manner).words]
    missing = ["Slovenia", "Montenegro", "Kosovo", "Luxembourg", "Malta"]
    assert sorted(drawn) == sorted(TABLE[name] for name in TABLE if name not in missing)


def test_each_step_has_the_parts_of_those_before_it():
    """The first step is a map already, and only the last has a title and a credit."""
    chart = load_example(STEM, "chart")["chart"]
    assert [len(chart(step).parts) for step in (1, 2, 3)] == [3, 4, 5]
    assert [bool(chart(step).title) for step in (1, 2, 3)] == [False, False, True]
    assert "Ember" in chart().credit


@pytest.mark.parametrize("step", [1, 3], ids=["the first", "the whole"])
def test_the_same_parts_are_printed_from_stone(step):
    """Only the manner differs."""
    chart = load_example(STEM, "chart")["chart"]
    usual, stone = chart(step), chart(step, "lithograph")
    assert usual.manner != stone.manner
    assert all(one is same for one, same in zip(usual.parts, stone.parts, strict=True))
