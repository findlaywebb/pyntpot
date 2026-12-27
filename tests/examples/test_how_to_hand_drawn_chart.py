"""The chart how-to draws the hours of day and dark, right to a few minutes, and its guide quotes the script."""

from datetime import UTC, datetime

import numpy as np
import pytest
from PIL import Image

from support import REPO_ROOT
from support.examples import EXAMPLES_DIR, load_example, load_script, run_example
from support.site_pages import fenced_blocks

STEM = "how_to_hand_drawn_chart"


def test_the_chart_is_coloured_for_the_longer_of_the_two(tmp_path):
    """One picture: ochre between the curves in June, blue in January and December, and paper outside them."""
    path = run_example(STEM, tmp_path / "out")
    assert list(path.parent.iterdir()) == [path]
    with Image.open(path) as image:
        assert (image.mode, image.size) == ("RGB", (960, 720))
        pixels = np.asarray(image, np.int16)

    def patch(x: int, y: int) -> np.ndarray:
        return np.median(pixels[y - 12 : y + 12, x - 12 : x + 12], axis=(0, 1))

    june, january, december, outside = (
        patch(*at) for at in ((430, 390), (90, 390), (840, 390), (240, 180))
    )
    assert june[0] > june[2] + 60
    assert january[2] >= january[0]
    assert december[2] >= december[0]
    assert outside.min() > 200


def test_the_hours_are_those_of_the_sun():
    """All year the day is within three minutes of the time the Sun spends over Ambleside's horizon."""
    chart = load_example(STEM, "chart")
    sky = load_script(EXAMPLES_DIR / "pictures" / "sky_positions.py", "sky")
    start = sky["days"](datetime(2025, 1, 1, tzinfo=UTC))
    days = np.arange(0, 365, 14)
    minutes = np.arange(1440) / 1440
    up = sky["sun_altitude"](start + days[:, None] + minutes, (chart["LATITUDE"], -2.96))
    hours = 24 * (up > chart["SUNSET"]).mean(axis=1)
    assert chart["daylight"](days + 0.5) == pytest.approx(hours, abs=0.05)


def test_the_curves_cross_twice():
    """The day passes the dark once in March and once in September."""
    drawn = load_example(STEM, "chart")["lines"]()
    turns = np.flatnonzero(np.diff(np.sign(drawn.day[:, 1] - drawn.dark[:, 1])))
    assert [59 <= turns[0] < 90, 243 <= turns[1] < 273, len(turns)] == [True, True, 2]


def test_the_guide_quotes_its_scripts():
    """Every Python block of the guide is marked as from one of its two scripts and is that script's own text."""
    page = REPO_ROOT / "docs" / "how-to" / "draw-a-chart-by-hand.md"
    sources = {
        f"<!-- from examples/{stem}.py -->": (EXAMPLES_DIR / f"{stem}.py").read_text()
        for stem in (STEM, "how_to_chart_from_a_table")
    }
    blocks = [block for block in fenced_blocks(page.read_text()) if block.lang == "python"]
    assert {block.marker for block in blocks} == set(sources)
    for block in blocks:
        assert block.code in sources[block.marker or ""], (
            f"{page.name}:{block.line} is not the script's text"
        )
