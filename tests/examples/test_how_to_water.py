"""The water how-to paints a map without and with one water option, offline, and each figure is one image."""

import numpy as np
import pytest
from golden.make_docs_images import fixture_options
from PIL import Image

from support.examples import run_example

FIGURES = (("lines", "ambleside"), ("bridges", "oxford"))


def test_an_unknown_figure_is_refused(tmp_path) -> None:
    """A figure the script does not have is a ValueError before any provider is read."""
    options = fixture_options("ambleside", tmp_path / "cache")
    with pytest.raises(ValueError, match="no such figure"):
        run_example("how_to_water", tmp_path / "out", figure="nonesuch", **options)


@pytest.mark.golden
@pytest.mark.parametrize(("figure", "fixture"), FIGURES, ids=[f for f, _ in FIGURES])
def test_the_option_changes_the_lower_cell(figure, fixture, tmp_path) -> None:
    """Each figure writes one RGB PNG, and its lower cell differs from its upper one."""
    options = fixture_options(fixture, tmp_path / "cache")
    path = run_example("how_to_water", tmp_path / "out", figure=figure, **options)

    assert list(path.parent.iterdir()) == [path]
    with Image.open(path) as image:
        assert image.mode == "RGB"
        pixels = np.asarray(image, np.int16)
    # The cells are 696 pixels wide from x = 12, the upper from y = 44, 40 pixels apart.
    cell_h = (pixels.shape[0] - 44 - 40 - 12) // 2
    upper = pixels[44 : 44 + cell_h, 12:708]
    lower = pixels[84 + cell_h : 84 + 2 * cell_h, 12:708]
    changed = (np.abs(upper - lower).max(axis=2) > 30).mean()
    assert 0.002 < changed < 0.2
