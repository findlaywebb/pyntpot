"""The map comparisons script paints one setting at several values, offline, and each figure is one image."""

import numpy as np
import pytest
from golden.make_docs_images import fixture_options
from PIL import Image

from support.examples import run_example


def test_an_unknown_figure_is_refused(tmp_path) -> None:
    """A figure the script does not have is a ValueError before any provider is read."""
    options = fixture_options("ambleside", tmp_path / "cache")
    with pytest.raises(ValueError, match="no such figure"):
        run_example("map_comparisons", tmp_path / "out", figure="nonesuch", **options)


def test_a_closer_interval_draws_more_contours(tmp_path) -> None:
    """The contours figure is one RGB PNG, and its 25 m cell holds more ink than its 100 m one."""
    options = fixture_options("ambleside", tmp_path / "cache")
    path = run_example("map_comparisons", tmp_path / "out", figure="contours", **options)

    assert list(path.parent.iterdir()) == [path]
    with Image.open(path) as image:
        assert image.mode == "RGB"
        pixels = np.asarray(image.convert("L"), np.int16)
    # The cells are 342 pixels wide from x = 12 and x = 366, below y = 40, over a margin of 12.
    left, right = ((pixels[40:-12, x : x + 342] < 200).mean() for x in (12, 366))
    assert right > 1.5 * left > 0
