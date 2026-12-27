"""The wheat plate made from parts says what its table does."""

import json

import numpy as np
import pytest
from PIL import Image

from support.examples import EXAMPLES_DIR, load_example, run_example

STEM = "wheat_from_a_table"
TABLE = json.loads((EXAMPLES_DIR / "pictures" / "data" / "history" / "playfair.json").read_text())


def test_the_bars_and_the_line_are_read_back_off_the_plate():
    """The tops of the bars and the points of the wages' line are the table's shillings; its last year only ends a bar."""
    chart = load_example(STEM, "wheat")["chart"]()
    bars, wages = chart.parts[2], chart.parts[4]
    tops = [bar[:, 1].min() for bar in bars.shapes()]
    _, prices = bars.on.read([(0, top) for top in tops])
    assert prices == pytest.approx(TABLE["wheat"]["Wheat"][:-1], abs=1e-6)
    assert list(wages.up) == TABLE["wheat"]["Wages"]


def test_the_plate_is_painted(tmp_path):
    """At a quarter of its size it is one file of that size, ochre in the bars and blue under the line of wages."""
    path = run_example(STEM, tmp_path / "out", scale=0.25)
    assert list(path.parent.iterdir()) == [path]
    with Image.open(path) as image:
        assert image.size == (800, 495)
        pixels = np.asarray(image.convert("RGB"), np.int16)
    bar, wages = (
        np.median(pixels[y - 3 : y + 3, x - 3 : x + 3], axis=(0, 1))
        for x, y in ((655, 300), (655, 385))
    )
    assert bar[0] > bar[2] + 40
    assert wages[2] > wages[0] - 10
