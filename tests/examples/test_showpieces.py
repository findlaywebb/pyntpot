"""The ten showpieces paint offline, at a small width, and the same picture each time.

A small one is a quick proof and not the full-size picture made smaller. The full-size ones are
pinned with the rest of the docs images.
"""

import pytest
from PIL import Image

from support.examples import run_example

#: Each showpiece's script, and its height over its width.
SHAPES: dict[str, float] = {
    "agate": 1.0,
    "alphabet": 1.27,
    "dahlia": 4 / 3,
    "dark_hours": 0.62,
    "hachures": 1801 / 2200,
    "koi": 1.3,
    "murmuration": 0.6,
    "prelude": 0.54,
    "skye_poster": 1.47,
    "star_chart": 1.0,
}
#: The width each is painted at here, in pixels.
WIDTH = 260


@pytest.mark.parametrize("stem", SHAPES, ids=SHAPES)
def test_a_showpiece_paints_the_same_picture_twice(stem, tmp_path):
    """A showpiece writes one picture of its shape, neither blank nor different the second time."""
    first = run_example(stem, tmp_path / "first", size=WIDTH)
    again = run_example(stem, tmp_path / "again", size=WIDTH)
    assert first.name == f"{stem.replace('_', '-')}.png"
    assert list(first.parent.iterdir()) == [first]
    assert first.read_bytes() == again.read_bytes()
    with Image.open(first) as image:
        assert image.width == WIDTH
        assert image.height == pytest.approx(WIDTH * SHAPES[stem], abs=1.5)
        darkest, palest = zip(*image.convert("RGB").getextrema(), strict=True)
    assert max(darkest) < 120
    assert min(palest) > 200
