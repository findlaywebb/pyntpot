"""A picture's painted folder is read when its stamp is there and is of the committed picture, and not otherwise."""

import json
from pathlib import Path

import pytest

from support.painted import (
    FullSize,
    painted_from,
    read_full_size,
    stage_path,
    tile_path,
    write_stamp,
)

_COMMITTED = b"the committed picture"


def _stamped(folder: Path) -> Path:
    """Return a folder stamped as a sheet of 1,100 by 600 pixels with two stages."""
    write_stamp(folder, "abc", _COMMITTED, (1100, 600), ("paper_plate", "wash"))
    return folder


def test_a_stamped_folder_says_what_was_painted(tmp_path: Path) -> None:
    """The size, the stages and the inputs' hash come back as they were written, into a folder that was not there."""
    folder = _stamped(tmp_path / "one-dot")
    assert read_full_size(folder, _COMMITTED) == FullSize((1100, 600), ("paper_plate", "wash"))
    assert painted_from(folder) == "abc"


def test_the_tiles_are_named_row_by_row(tmp_path: Path) -> None:
    """A sheet of 1,100 by 600 pixels has two rows of three tiles, and stages are numbered in two figures."""
    full = read_full_size(_stamped(tmp_path), _COMMITTED)
    assert full is not None
    assert full.tiles == (
        "tiles/0-0.webp",
        "tiles/1-0.webp",
        "tiles/2-0.webp",
        "tiles/0-1.webp",
        "tiles/1-1.webp",
        "tiles/2-1.webp",
    )
    assert tile_path(4, 11) == "tiles/4-11.webp"
    assert stage_path(3) == "stages/03.webp"


def test_what_was_painted_for_another_picture_is_not_shown(tmp_path: Path) -> None:
    """Once the committed file has changed the folder gives nothing to show, and still says what it was painted from."""
    folder = _stamped(tmp_path)
    assert read_full_size(folder, b"another picture") is None
    assert painted_from(folder) == "abc"


def test_a_folder_with_no_stamp_is_not_read(tmp_path: Path) -> None:
    """The stamp is written last, so a folder without one is half painted, and one that is not there is not painted."""
    (tmp_path / "tiles").mkdir()
    for folder in (tmp_path, tmp_path / "none"):
        assert read_full_size(folder, _COMMITTED) is None
        assert painted_from(folder) is None


@pytest.mark.parametrize(
    "stamp",
    ["", '{"inputs": "abc"', json.dumps({"inputs": "abc", "size": [10, 10]})],
    ids=["empty", "cut-short", "of-another-shape"],
)
def test_a_stamp_that_cannot_be_read_is_none(
    tmp_path: Path, stamp: str, caplog: pytest.LogCaptureFixture
) -> None:
    """A damaged stamp has its picture painted again and not the build stopped, and the log names it."""
    (tmp_path / "stamp.json").write_text(stamp)
    assert read_full_size(tmp_path, _COMMITTED) is None
    assert painted_from(tmp_path) is None
    assert str(tmp_path) in caplog.text
