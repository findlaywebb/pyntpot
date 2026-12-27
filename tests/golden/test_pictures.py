"""The gallery's pins: each committed picture is what its script paints now.

Exact mode compares pixels. With `--golden-tolerance` it compares block by block, within the
bounds of `support.lossy`, because a lossy file has no closer match on another machine (ADR 0115).
There is no master. This module is the dearest in the golden suite: `-m golden
--ignore=tests/golden/test_pictures.py` is the suite without it.
"""

from pathlib import Path

import pytest
from golden.make_pictures import paint_picture

from support import REPO_ROOT
from support.lossy import same_picture
from support.pictures import GALLERY_DIR, Family, Picture, families, picture_path

pytestmark = pytest.mark.golden

_PICTURES = [(family, picture) for family in families() for picture in family.pictures]


@pytest.mark.parametrize(
    ("family", "picture"), _PICTURES, ids=[picture_path(*entry) for entry in _PICTURES]
)
def test_each_picture_is_what_its_script_paints(
    tmp_path: Path, golden_tolerance: bool, family: Family, picture: Picture
) -> None:
    """The committed picture is a fresh paint encoded the same way: exactly, or within the tolerance off the pinning machine."""
    committed = GALLERY_DIR / picture_path(family, picture)
    painted = paint_picture(picture, tmp_path / "work")
    same = same_picture(painted, committed.read_bytes(), exact=not golden_tolerance)
    if not same:
        # Kept at its repository path, where CI's failure step looks for what to draw.
        fresh = tmp_path / "fresh" / committed.relative_to(REPO_ROOT)
        fresh.parent.mkdir(parents=True)
        fresh.write_bytes(painted)
    assert same, f"{picture_path(family, picture)} is not what {picture.script}.py paints"
