"""What an abstract can be measured by: paper left bare, weight to one side, and a proof that is the same picture."""

import numpy as np
import pytest
from PIL import Image

from support.examples import run_script
from support.pictures import GALLERY_DIR, PICTURES_DIR, families, picture_path

pytestmark = pytest.mark.picture

_FAMILY = next(family for family in families() if family.name == "abstracts")
_ALL = pytest.mark.parametrize("picture", _FAMILY.pictures, ids=[p.name for p in _FAMILY.pictures])
#: How much darker than the paper a place is before it counts as painted, in levels of 255.
PAINTED = 26


def _tone(path, width=240) -> np.ndarray:
    """Return a picture's lightness, brought down to a width."""
    with Image.open(path) as image:
        size = width, round(width * image.height / image.width)
        return np.asarray(image.convert("L").resize(size, Image.Resampling.BOX), np.float32)


@_ALL
def test_an_abstract_leaves_paper_and_leans_to_one_side(picture) -> None:
    """At least a fifth of the sheet is bare, and the middle of the dark is off the middle of the sheet."""
    tone = _tone(GALLERY_DIR / picture_path(_FAMILY, picture))
    dark = np.clip(np.quantile(tone, 0.95) - tone, 0, None)
    assert (dark < PAINTED).mean() > 0.2
    down, across = np.indices(tone.shape)
    off = [
        abs((at * dark).sum() / dark.sum() / tone.shape[n] - 0.5)
        for n, at in ((0, down), (1, across))
    ]
    assert max(off) > 0.03


@_ALL
def test_a_proof_is_of_the_same_picture(picture, tmp_path) -> None:
    """A proof a tenth of the size has its lights and darks where the print has them."""
    proof = _tone(run_script(PICTURES_DIR / f"{picture.script}.py", tmp_path, size=280), 40)
    shown = _tone(GALLERY_DIR / picture_path(_FAMILY, picture), 40)
    rows = min(len(proof), len(shown))
    assert np.corrcoef(proof[:rows].ravel(), shown[:rows].ravel())[0, 1] > 0.9
