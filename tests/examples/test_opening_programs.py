"""Each Painting with Python page opens with a short program that runs offline and is quoted whole.

An opening program is `examples/opening_<stem>.py`: it paints its page's idea and nothing
else, with no network and no file but the picture it writes. Its page quotes the whole
file, under a `<!-- from examples/opening_<stem>.py -->` marker, before any other code, so
a reader can copy the block and run it. That the quote is the script's text is also
`tests/docs/test_tutorial_quotes.py`'s job; this holds that it is all of it and comes first.
"""

import numpy as np
import pytest
from PIL import Image

from support import REPO_ROOT
from support.examples import EXAMPLES_DIR, run_example
from support.site_pages import fenced_blocks

_PAGES = REPO_ROOT / "docs" / "tutorials" / "painting-with-python"

#: Each opening program's stem after `opening_`, with its page and its picture's width and height.
OPENINGS: dict[str, tuple[str, tuple[int, int]]] = {
    "curves": ("curves.md", (360, 360)),
    "symmetry": ("symmetry.md", (360, 360)),
    "fractals": ("fractals.md", (300, 420)),
    "pictures": ("pictures.md", (420, 280)),
    "vector_drawing": ("vector-drawing.md", (360, 240)),
    "cased_strokes": ("cased-strokes.md", (360, 160)),
}


def test_every_page_but_the_index_has_an_opening_program() -> None:
    """The pages with an opening program are every Painting with Python page except the index."""
    pages = {page.name for page in _PAGES.glob("*.md")} - {"index.md"}
    assert {page for page, _ in OPENINGS.values()} == pages


@pytest.mark.parametrize("stem", list(OPENINGS), ids=list(OPENINGS))
def test_the_program_writes_its_picture(stem: str, tmp_path) -> None:
    """The program writes one PNG of its size, and the picture is not one flat colour."""
    path = run_example(f"opening_{stem}", tmp_path)
    assert list(tmp_path.iterdir()) == [path]
    assert path.name == f"opening-{stem.replace('_', '-')}.png"
    with Image.open(path) as image:
        assert image.mode == "RGB"
        assert image.size == OPENINGS[stem][1]
        pixels = np.asarray(image)
    low, high = pixels.min(axis=(0, 1)), pixels.max(axis=(0, 1))
    assert (low != high).all(), (low, high)


@pytest.mark.parametrize("stem", list(OPENINGS), ids=list(OPENINGS))
def test_the_page_opens_with_the_whole_program(stem: str) -> None:
    """The page's first Python block is the whole of its opening program, under its marker."""
    page = _PAGES / OPENINGS[stem][0]
    first = next(block for block in fenced_blocks(page.read_text()) if block.lang == "python")
    assert first.marker == f"<!-- from examples/opening_{stem}.py -->"
    assert first.code == (EXAMPLES_DIR / f"opening_{stem}.py").read_text().rstrip("\n")


@pytest.mark.parametrize("stem", list(OPENINGS), ids=list(OPENINGS))
def test_the_program_is_short(stem: str) -> None:
    """The program is at most 70 lines, so it fits on a page as one block."""
    assert len((EXAMPLES_DIR / f"opening_{stem}.py").read_text().splitlines()) <= 70
