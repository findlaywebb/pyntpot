"""The SVG drawing how-to paints a drawing offline, and its guide quotes the script's own code."""

import numpy as np
import pytest
from PIL import Image

from pyntpot.ink import read_svg

from support import REPO_ROOT
from support.examples import EXAMPLES_DIR, run_example
from support.site_pages import fenced_blocks
from support.svg import drawing

STEM = "how_to_svg_drawing"


def pixels(path) -> np.ndarray:
    """The picture as signed integers, for differences."""
    with Image.open(path) as image:
        assert image.mode == "RGB"
        return np.asarray(image, np.int16)


def test_the_default_drawing_reads_whole():
    """All 17 paths are read: eight washes, then nine strokes with their pens."""
    path = EXAMPLES_DIR / "drawings" / "fell.svg"
    shapes = read_svg(path, w=600, h=400)
    assert [s.name for s in shapes[:4]] == ["sun", "far-fell", "main-fell", "tarn"]
    assert [s.stroke is None for s in shapes] == [True] * 8 + [False] * 9
    assert [s.classes for s in shapes[8:13]] == [
        ("pen",),
        ("pen",),
        ("pen",),
        ("track",),
        ("beck",),
    ]
    assert len(shapes[10].lines) == 28
    assert (shapes[3].fill, shapes[12].stroke_width) == ("#9ec4de", 2)


def test_the_default_drawing_is_painted(tmp_path):
    """Without a drawing the script paints the repository's own, as one 720 by 480 PNG."""
    path = run_example(STEM, tmp_path / "out")
    assert list(path.parent.iterdir()) == [path]
    assert path.name == "drawing.png"
    painted = pixels(path)
    assert painted.shape == (480, 720, 3)
    # The sun is yellow and the main fell green; the margin is paper.
    sun, fell, margin = painted[155, 170], painted[220, 520], painted[20, 360]
    assert sun[0] > sun[2] + 60
    assert fell[1] > fell[0] > fell[2]
    assert margin.min() > 180


@pytest.mark.parametrize(
    ("body", "inside"),
    [
        ('<rect x="30" y="30" width="40" height="40" fill="#4f7d36"/>', (240, 360)),
        (
            '<path class="beck" fill="none" stroke="#2a7ab0" stroke-width="4" d="M 5 50 H 95"/>',
            (240, 360),
        ),
    ],
    ids=["a wash", "an inked line"],
)
def test_a_drawing_of_the_readers_own(tmp_path, body, inside):
    """A named drawing is painted where it lies, and the paper is bare away from it."""
    source, blank = tmp_path / "own.svg", tmp_path / "blank.svg"
    source.write_text(drawing(body))
    blank.write_text(drawing(""))
    own = pixels(run_example(STEM, tmp_path / "own", drawing=source))
    paper = pixels(run_example(STEM, tmp_path / "paper", drawing=blank))
    change = np.abs(own - paper).max(axis=2)
    assert change[inside] > 30
    assert change[60, 60] <= 2


def test_the_guide_quotes_its_script():
    """Every Python block of the guide is marked as from the script and is its own text."""
    page = REPO_ROOT / "docs" / "how-to" / "paint-an-svg-drawing.md"
    source = (EXAMPLES_DIR / f"{STEM}.py").read_text()
    blocks = [block for block in fenced_blocks(page.read_text()) if block.lang == "python"]
    assert blocks, f"{page.name} quotes nothing"
    for block in blocks:
        assert block.marker == f"<!-- from examples/{STEM}.py -->", f"{page.name}:{block.line}"
        assert block.code in source, f"{page.name}:{block.line} is not the script's text"
