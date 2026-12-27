"""The gallery's pins: each committed picture is what its script paints now.

The machine that painted them compares exactly: the file's pixels, and the block means kept of the
paint. With `--golden-tolerance` the fresh paint's block means are compared with the kept ones,
before anything is encoded, because no lossy file has a closer match on another machine (ADR 0115).
These are the dearest tests in the golden suite: `-m "golden and not picture"` is the suite without them.
"""

import io
from pathlib import Path

import numpy as np
import pytest
from golden.make_pictures import paint_picture
from PIL import Image

from support import REPO_ROOT
from support.block_means import PAINT_BOUND, as_png, block_means, furthest_block
from support.pictures import (
    GALLERY_DIR,
    MEANS_DIR,
    Family,
    Picture,
    families,
    means_path,
    picture_path,
)

pytestmark = [pytest.mark.golden, pytest.mark.picture]

_PICTURES = [(family, picture) for family in families() for picture in family.pictures]


def _pixels(file: bytes) -> np.ndarray:
    """Return an encoded picture's pixels."""
    with Image.open(io.BytesIO(file)) as opened:
        return np.asarray(opened.convert("RGB"))


@pytest.mark.parametrize(
    ("family", "picture"), _PICTURES, ids=[picture_path(*entry) for entry in _PICTURES]
)
def test_each_picture_is_what_its_script_paints(
    tmp_path: Path, golden_tolerance: bool, family: Family, picture: Picture
) -> None:
    """A fresh paint has the kept block means within the bound; exactly, it has them and the file's pixels to the last bit."""
    committed = GALLERY_DIR / picture_path(family, picture)
    kept = (MEANS_DIR / means_path(family, picture)).read_bytes()
    painted = paint_picture(picture, tmp_path / "work")
    # Kept at its repository path until it has passed, where CI's failure step looks for what to draw.
    fresh = tmp_path / "fresh" / committed.relative_to(REPO_ROOT)
    fresh.parent.mkdir(parents=True)
    fresh.write_bytes(painted.file)
    if golden_tolerance:
        away = furthest_block(painted.shown, kept)
        assert away <= PAINT_BOUND, f"a block of {picture.name} has moved {away:.1f} levels"
    else:
        assert np.array_equal(_pixels(painted.file), _pixels(committed.read_bytes()))
        assert np.array_equal(_pixels(as_png(block_means(painted.shown))), _pixels(kept))
    fresh.unlink()
