"""The look sheet shows a picture as it is: crops pixel for pixel, from the places it says."""

from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from support.examples import EXAMPLES_DIR, load_example

_LOOK = load_example("look", "example_look")
SIDE, GAP, LINE = _LOOK["SIDE"], _LOOK["GAP"], _LOOK["LINE"]


@pytest.fixture
def picture(tmp_path: Path) -> Path:
    """Write a grey-grained picture with one patch of black and white and one quite flat, and return it."""
    grain = np.random.default_rng(2).integers(110, 140, (1400, 1900), np.uint8)
    grain[160:560, 1000:1400] = np.indices((400, 400)).sum(0) % 2 * 255
    grain[900:1300, 420:840] = 128
    path = tmp_path / "grain.png"
    Image.fromarray(grain).convert("RGB").save(path)
    return path


def _cell(sheet: Image.Image, index: int, down: int = 0) -> np.ndarray:
    """Return the pixels of a crop on the sheet, counting along its rows from the row `down`."""
    row, over = divmod(index, 4)
    left, top = over * (SIDE + GAP), down + row * (LINE + SIDE + GAP) + LINE
    return np.asarray(sheet.crop((left, top, left + SIDE, top + SIDE)))


def test_each_crop_is_the_pictures_own_pixels(picture: Path, tmp_path: Path) -> None:
    """The corners and the centre are cut where they say, and not one pixel is resampled."""
    _, crops = _LOOK["look"](picture, tmp_path / "out")
    whole = np.asarray(Image.open(picture))
    sheet = Image.open(crops)
    assert sheet.width < 1500
    right, foot = 1900 - SIDE, 1400 - SIDE
    for index, (x, y) in enumerate(
        ((0, 0), (right, 0), (right // 2, foot // 2), (0, foot), (right, foot))
    ):
        assert np.array_equal(_cell(sheet, index), whole[y : y + SIDE, x : x + SIDE])


def test_the_busiest_and_the_emptiest_are_found(picture: Path, tmp_path: Path) -> None:
    """The sixth crop is mostly the checked patch, and the seventh mostly the flat one."""
    _, crops = _LOOK["look"](picture, tmp_path / "out")
    sheet = Image.open(crops)
    assert np.isin(_cell(sheet, 5), (0, 255)).mean() > 0.6
    assert (_cell(sheet, 6) == 128).mean() > 0.6


def test_a_second_picture_is_shown_beside_at_the_firsts_width(
    picture: Path, tmp_path: Path
) -> None:
    """A wider picture is brought down to the first one's width, and its crops stand under the first's."""
    other = tmp_path / "scan.png"
    Image.new("RGB", (3800, 2000), "navy").save(other)
    whole, crops = _LOOK["look"](picture, tmp_path / "out", beside=other)
    assert [path.name for path in (whole, crops)] == ["grain-whole.png", "grain-crops.png"]
    down = 2 * (LINE + SIDE + GAP) - GAP + 3 * GAP
    with Image.open(crops) as sheet:
        assert sheet.height == 2 * down - 3 * GAP
        assert (_cell(sheet, 0, down) == (0, 0, 128)).all()
    with Image.open(whole) as both:
        assert both.size == (740 + 3 * GAP + 740, 545)


def test_a_script_is_painted_first_and_a_small_picture_is_not_enlarged(tmp_path: Path) -> None:
    """A script's picture is painted at the size asked for, kept, and cropped at its own size."""
    whole, _ = _LOOK["look"](EXAMPLES_DIR / "pictures" / "agate.py", tmp_path, size=200)
    with Image.open(tmp_path / "agate.png") as image, Image.open(whole) as small:
        assert image.size == small.size == (200, 200)
