"""Every picture of the gallery paints offline at a small width, in its own shape and in more than one tone.

A small one is a quick proof and not the full-size picture made smaller. That a script paints the same
picture each time is what the full-size pin proves (`tests/golden/test_pictures.py`), and what
`tests/architecture/test_picture_scripts.py` guards.
"""

import pytest
from PIL import Image

from support.examples import run_script
from support.pictures import GALLERY_DIR, PICTURES_DIR, families, picture_path

pytestmark = pytest.mark.picture

_PICTURES = [(family, picture) for family in families() for picture in family.pictures]
#: The width each is painted at here, in pixels.
WIDTH = 260


@pytest.mark.parametrize(
    ("family", "picture"), _PICTURES, ids=[picture.name for _, picture in _PICTURES]
)
def test_a_picture_paints_small(family, picture, tmp_path):
    """The script writes one picture, named for it, of the committed one's shape and not of one flat tone."""
    written = run_script(PICTURES_DIR / f"{picture.script}.py", tmp_path / "out", size=WIDTH)
    assert written.name == f"{picture.name}.png"
    assert list(written.parent.iterdir()) == [written]
    with Image.open(GALLERY_DIR / picture_path(family, picture)) as opened:
        shape = opened.height / opened.width
    with Image.open(written) as image:
        assert image.width == WIDTH
        assert image.height == pytest.approx(WIDTH * shape, abs=1.5)
        darkest, palest = zip(*image.convert("RGB").getextrema(), strict=True)
    assert min(high - low for low, high in zip(darkest, palest, strict=True)) > 80
