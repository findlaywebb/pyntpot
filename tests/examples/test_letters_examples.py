"""The lettering, composition, wordmark and own-shapes scripts run offline and each writes its image alone."""

import numpy as np
import pytest
from PIL import Image

from support.examples import run_example

#: Each script's finished image size, width by height in pixels.
SIZES: dict[str, tuple[int, int]] = {
    "lettering": (360, 240),
    "composition": (480, 320),
    "word": (640, 360),
    "how_to_own_shapes": (480, 320),
}


@pytest.mark.parametrize("stem", list(SIZES), ids=list(SIZES))
def test_the_script_writes_an_image(stem, tmp_path):
    """The script writes one PNG of the rung's size that is not one flat colour."""
    path = run_example(stem, tmp_path)
    assert path.is_file()
    assert path.parent == tmp_path
    assert path.suffix == ".png"
    with Image.open(path) as image:
        assert image.mode == "RGB"
        assert image.size == SIZES[stem]
        pixels = np.asarray(image)
    assert (pixels.min(axis=(0, 1)) != pixels.max(axis=(0, 1))).all()


@pytest.mark.parametrize("stem", list(SIZES), ids=list(SIZES))
def test_the_script_writes_its_image_and_no_plate_file(stem, tmp_path):
    """The lettering is laid in memory, so the image is the only file in the output directory."""
    path = run_example(stem, tmp_path)
    assert list(tmp_path.iterdir()) == [path]


@pytest.mark.parametrize("stem", list(SIZES), ids=list(SIZES))
def test_the_name_is_lettered_inside_the_margins(stem, tmp_path):
    """The four corners are paper, lighter than the darkest pixel, which is the name's ink."""
    path = run_example(stem, tmp_path)
    with Image.open(path) as image:
        grey = np.asarray(image.convert("L"), np.int16)
    corners = (grey[0, 0], grey[0, -1], grey[-1, 0], grey[-1, -1])
    assert min(corners) - grey.min() > 60
