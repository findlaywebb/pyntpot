"""The Painting with Python scripts take their own pictures apart, and refuse a figure they do not have."""

import numpy as np
import pytest
from PIL import Image

from support.examples import run_example

#: Each script with a figure of parts, the figure, and the file it writes.
PARTS: dict[str, tuple[str, str]] = {
    "kaleidoscope": ("moves", "kaleidoscope-moves.png"),
    "derwentwater": ("stages", "derwentwater-stages.png"),
    "fern": ("maps", "fern-maps.png"),
}


@pytest.mark.parametrize("stem", list(PARTS), ids=list(PARTS))
def test_an_unknown_figure_is_refused(stem: str, tmp_path) -> None:
    """A figure the script does not have is a ValueError that lists the figures."""
    with pytest.raises(ValueError, match=f"no such figure.*{PARTS[stem][0]}"):
        run_example(stem, tmp_path, figure="nonesuch")


@pytest.mark.parametrize("stem", list(PARTS), ids=list(PARTS))
def test_the_parts_are_one_image_of_the_width_asked(stem: str, tmp_path) -> None:
    """The figure of parts is one RGB PNG as wide as `size` and not one flat colour."""
    figure, name = PARTS[stem]
    path = run_example(stem, tmp_path, figure=figure, size=360)
    assert list(tmp_path.iterdir()) == [tmp_path / name] == [path]
    with Image.open(path) as image:
        assert (image.mode, image.width) == ("RGB", 360)
        pixels = np.asarray(image)
    assert (pixels.min(axis=(0, 1)) != pixels.max(axis=(0, 1))).all()
