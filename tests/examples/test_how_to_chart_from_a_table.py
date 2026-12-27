"""The how-to's chart shows its table, and each of its steps adds to the one before."""

import json

import numpy as np
import pytest
from PIL import Image

from support.examples import EXAMPLES_DIR, load_example, run_example

STEM = "how_to_chart_from_a_table"
DATA = EXAMPLES_DIR / "pictures" / "data" / "history" / "playfair.json"
TABLE = json.loads(DATA.read_text())["east_indies"]


def test_the_exports_are_read_back_off_the_picture(tmp_path):
    """Wherever no line of the grid is near, the darkest ink about a year's value is within 3 pixels of it."""
    path = run_example(STEM, tmp_path / "out", step=2)
    with Image.open(path) as image:
        assert image.size == (960, 660)
        # The stripe beside the line is red, so it is only the ink that is dark in the red channel.
        red = np.asarray(image.convert("RGB"), np.int16)[..., 0]
    plate = load_example(STEM, "chart")["plate"]
    read = []
    for year, amount in zip(TABLE["Year"], TABLE["Exports"], strict=True):
        if not 60 < amount % 200 < 140 or year % 10 in {0, 1, 9} or 1754 < year < 1763:
            continue
        ((x, y),) = plate.at(year, amount).round().astype(int)
        read.append(int(red[y - 8 : y + 9, x].argmin()) - 8)
    assert len(read) > 15
    assert np.abs(read).max() <= 3


def test_each_step_has_the_parts_of_those_before_it():
    """After the first step there are four parts, and the last chart has every part and the note."""
    chart = load_example(STEM, "chart")["chart"]
    counts = [len(chart(step).parts) for step in (1, 2, 3, 4)]
    assert counts == [4, 6, 7, 9]
    assert [bool(chart(step).note) for step in (3, 4)] == [False, True]


@pytest.mark.parametrize("manner", ["lithograph", "gouache"])
def test_the_same_parts_are_made_in_any_manner(manner):
    """Only the manner differs, so each part has the same places."""
    chart = load_example(STEM, "chart")["chart"]
    usual, other = chart(), chart(manner=manner)
    assert usual.manner != other.manner
    assert all(one is same for one, same in zip(usual.parts, other.parts, strict=True))
