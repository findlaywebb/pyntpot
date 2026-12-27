"""The recipe how-to paints its two drawings, and its guide quotes the script and the recipes."""

import numpy as np
import pytest
from PIL import Image

from pyntpot.ink import read_recipe, read_svg, select

from support import REPO_ROOT
from support.examples import EXAMPLES_DIR, run_example
from support.site_pages import fenced_blocks

STEM = "how_to_drawing_recipe"
DRAWINGS = EXAMPLES_DIR / "drawings"
FIGURES = ("tortoiseshell", "dog-rose")


@pytest.mark.parametrize(
    ("figure", "size", "coloured", "bare"),
    [
        ("tortoiseshell", (320, 240), (250, 150), (70, 160)),
        ("dog-rose", (256, 320), (142, 50), (24, 215)),
    ],
    ids=FIGURES,
)
def test_a_proof_is_painted_and_a_part_of_it_left_bare(tmp_path, figure, size, coloured, bare):
    """One picture at a third of the size: colour on one side, and paper within the pencilled part."""
    path = run_example(STEM, tmp_path / "out", figure=figure, scale=1 / 3)
    assert [one.name for one in path.parent.iterdir()] == [f"{figure}.png"]
    with Image.open(path) as image:
        assert (image.mode, image.size) == ("RGB", size)
        pixels = np.asarray(image, np.int16)

    def patch(x: int, y: int) -> np.ndarray:
        return np.median(pixels[y - 4 : y + 5, x - 4 : x + 5], axis=(0, 1))

    red, green, _ = patch(*coloured)
    assert red > green + 50
    assert patch(*bare).min() > 190


@pytest.mark.parametrize("figure", FIGURES)
def test_every_part_a_recipe_names_is_in_its_drawing(figure):
    """No table of either recipe is for a class that the drawing does not have."""
    shapes = read_svg(DRAWINGS / f"{figure}.svg", w=300, h=300)
    recipe = read_recipe(DRAWINGS / f"{figure}.toml")
    names = [name for selector in recipe.parts for name in str(selector).split(",")]
    assert [name for name in names if not select(shapes, name)] == []


def test_the_guide_quotes_its_files():
    """Every Python and TOML block of the guide is marked with the file it is from and is its own text."""
    page = REPO_ROOT / "docs" / "how-to" / "redraw-and-paint-a-drawing.md"
    blocks = [one for one in fenced_blocks(page.read_text()) if one.lang in {"python", "toml"}]
    assert {block.lang for block in blocks} == {"python", "toml"}
    sources = [f"examples/{STEM}.py", *(f"examples/drawings/{name}.toml" for name in FIGURES)]
    texts = {f"<!-- from {source} -->": (REPO_ROOT / source).read_text() for source in sources}
    for block in blocks:
        assert block.marker in texts, f"{page.name}:{block.line}"
        assert block.code in texts[block.marker], f"{page.name}:{block.line} is not the file's text"
