"""The style field maps script paints one field's values side by side, offline."""

import numpy as np
import pytest
from golden.make_docs_images import fixture_options
from PIL import Image

from support.examples import run_example


def test_an_unknown_figure_is_refused(tmp_path) -> None:
    """A figure the script does not have is a ValueError before any provider is read."""
    options = fixture_options("ambleside", tmp_path / "cache")
    with pytest.raises(ValueError, match="no such figure"):
        run_example("style_field_maps", tmp_path / "out", figure="nonesuch", **options)


@pytest.mark.golden
def test_the_second_map_is_painted_with_its_own_value(tmp_path) -> None:
    """The land cover figure is one RGB PNG whose right-hand map differs from its left."""
    options = fixture_options("ambleside", tmp_path / "cache")
    path = run_example("style_field_maps", tmp_path / "out", figure="land-cover", **options)

    assert list(path.parent.iterdir()) == [path]
    with Image.open(path) as image:
        assert image.mode == "RGB"
        pixels = np.asarray(image, np.int16)
    # The cells are 342 pixels wide from x = 12 and x = 366, below y = 40, over a margin of 12.
    left, right = pixels[40:-12, 12:354], pixels[40:-12, 366:708]
    changed = (np.abs(left - right).max(axis=2) > 15).mean()
    assert 0.02 < changed < 0.5
