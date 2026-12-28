"""Adding a picture, whole: a family of one tiny picture goes from its two files to its pages and its pin.

The family is written into a temporary directory, and is not in the gallery.
"""

from pathlib import Path

import pytest
from golden.make_pictures import add_picture, paint_picture, thumbnail
from PIL import Image

from support.block_means import PAINT_BOUND, as_png, block_means, furthest_block
from support.picture_pages import NAV_END, NAV_START, write_pages
from support.pictures import Family, families

_FAMILY = '''\
title = "Marks"
place = 1
intro = "The smallest pictures there are."

[[picture]]
script = "one_dot"
title = "One dot"
alt = "A blue dot on cream paper"
how = """
A disc, washed once with `wash`.
"""
data = "Drawn from nothing. Public domain."
width = 600
'''

_SCRIPT = '''\
"""One blue dot."""

from pathlib import Path

import numpy as np

from pyntpot.ink import Canvas, PaperStyle, Sheet, composite, paper_plate, save_image, wash


def main(out_dir: Path, size: int = 640) -> Path:
    """Paint the dot."""
    sheet = Sheet(w=size, h=size // 2, gran_px=4.0, seed=3)
    y, x = np.mgrid[0 : sheet.h, 0 : sheet.w]
    dot = (np.hypot(x - size / 2, y - size / 4) < size / 6).astype(np.float32)
    paper = paper_plate(sheet, Canvas.pixels(w=sheet.w, h=sheet.h), PaperStyle())
    image = composite([(wash(dot, sheet, body=BODY, pool=0.2), (0.1, 0.3, 0.7))], paper, PaperStyle())
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / "one-dot.png"
    save_image(image, path, seed=3)
    return path


BODY = 0.5
'''


@pytest.fixture
def scripts(tmp_path: Path) -> Path:
    """Return a directory with the two files that adding a picture takes, and a family still empty."""
    folder = tmp_path / "scripts"
    folder.mkdir()
    (folder / "one_dot.py").write_text(_SCRIPT, encoding="utf-8")
    (folder / "marks.toml").write_text(_FAMILY, encoding="utf-8")
    (folder / "later.toml").write_text('title = "Later"\nplace = 0\nintro = "None yet."\n')
    return folder


def _marks(scripts: Path) -> Family:
    """Return the one family that has a picture."""
    (later, marks) = families(scripts)
    assert (later.name, later.pictures) == ("later", ())
    return marks


class TestAddingAPicture:
    """What one script and one entry come to."""

    def test_the_picture_and_its_thumbnail_are_written(self, scripts: Path, tmp_path: Path) -> None:
        """The picture is brought down to its entry's width, its thumbnail is 240 high, and a mean is kept for each block."""
        marks = _marks(scripts)
        assert add_picture(marks, marks.pictures[0], tmp_path / "repo", scripts)
        sizes = {}
        for path in (path for path in (tmp_path / "repo").rglob("*") if path.is_file()):
            with Image.open(path) as opened:
                sizes[path.relative_to(tmp_path / "repo").as_posix()] = opened.size
        assert sizes == {
            "docs/pictures/marks/one-dot.webp": (600, 300),
            "docs/pictures/marks/thumbnails/one-dot.webp": (480, 240),
            "tests/golden/pictures/marks/one-dot.png": (37, 18),
        }

    def test_the_pages_and_the_nav_show_it(self, scripts: Path, tmp_path: Path) -> None:
        """The contact sheet, the family's page and the nav have it, and the empty family and an old page have gone."""
        gallery, config = tmp_path / "gallery", tmp_path / "mkdocs.yml"
        gallery.mkdir()
        (gallery / "gone.md").write_text("# A family that was\n")
        config.write_text(f"nav:\n{NAV_START}\n      - old.md\n{NAV_END}\n      - after.md\n")
        write_pages(families(scripts), gallery, config)
        assert {page.name for page in gallery.iterdir()} == {"index.md", "marks.md"}
        assert config.read_text() == (
            f"nav:\n{NAV_START}\n      - pictures/index.md\n      - Marks: pictures/marks.md\n"
            f"{NAV_END}\n      - after.md\n"
        )
        sheet, page = (gallery / "index.md").read_text(), (gallery / "marks.md").read_text()
        assert '[![One dot](marks/thumbnails/one-dot.webp "One dot")](marks.md#one-dot)' in sheet
        assert "uv run python examples/pictures/one_dot.py out/" in sheet
        assert page.endswith(
            "# Marks\n\n"
            '<p class="on-github" data-search-exclude>Reading this on GitHub? The same page is on '
            '<a href="https://findlaywebb.github.io/pyntpot/pictures/marks/">the documentation site</a>, '
            "with search and a menu.</p>\n\n"
            "The smallest pictures there are.\n\n## One dot\n\n"
            "![A blue dot on cream paper](marks/one-dot.webp)\n\n"
            "*Painted by `examples/pictures/one_dot.py`.*\n\n"
            "A disc, washed once with `wash`.\n\n"
            "**Data.** Drawn from nothing. Public domain.\n"
        )

    def test_its_pin_holds_until_its_script_changes(self, scripts: Path, tmp_path: Path) -> None:
        """A fresh paint is the kept picture, byte for byte; a wash a twenty-fifth stronger is past the bound."""
        picture = _marks(scripts).pictures[0]
        first = paint_picture(picture, tmp_path / "first", scripts)
        kept = as_png(block_means(first.shown))
        again = paint_picture(picture, tmp_path / "again", scripts)
        assert again.file == first.file
        assert furthest_block(again.shown, kept) <= PAINT_BOUND
        (scripts / "one_dot.py").write_text(_SCRIPT.replace("BODY = 0.5", "BODY = 0.52"))
        moved = paint_picture(picture, tmp_path / "moved", scripts)
        assert furthest_block(moved.shown, kept) > PAINT_BOUND

    def test_a_picture_over_its_budget_is_said_to_be(self, scripts: Path, tmp_path: Path) -> None:
        """A picture of pure noise weighs too much: it is written, and the answer is no."""
        noise = (
            "from pathlib import Path\n\nimport numpy as np\nfrom PIL import Image\n\n\n"
            "def main(out_dir: Path) -> Path:\n"
            "    out_dir.mkdir(exist_ok=True)\n"
            "    grey = np.random.default_rng(1).integers(0, 255, (900, 900, 3), np.uint8)\n"
            "    Image.fromarray(grey).save(out_dir / 'one-dot.png')\n"
            "    return out_dir / 'one-dot.png'\n"
        )
        (scripts / "one_dot.py").write_text(noise)
        text = _FAMILY.replace("width = 600", "width = 900\nquality = 95")
        (scripts / "marks.toml").write_text(text)
        marks = _marks(scripts)
        assert not add_picture(marks, marks.pictures[0], tmp_path / "repo", scripts)
        assert (tmp_path / "repo/docs/pictures/marks/one-dot.webp").is_file()


def test_a_picture_with_a_spot_has_its_detail_cut_from_its_own_paint(
    scripts: Path, tmp_path: Path
) -> None:
    """A normal run writes the detail too, at full size and not at the entry's width."""
    (scripts / "marks.toml").write_text('hang = [["one_dot@0.5,0.5"]]\n' + _FAMILY)
    marks = _marks(scripts)
    assert add_picture(marks, marks.pictures[0], tmp_path / "repo", scripts)
    with Image.open(tmp_path / "repo/docs/pictures/marks/details/one-dot.webp") as opened:
        assert opened.size == (640, 320)


def test_a_thumbnail_of_a_tall_picture_is_as_high_as_a_wide_ones(tmp_path: Path) -> None:
    """Height sets a thumbnail's size, so a row of them is level, until one is wider than twice its height."""
    sizes = []
    for size in ((400, 1000), (1000, 600), (1000, 200)):
        path = tmp_path / "picture.webp"
        Image.new("RGB", size, "navy").save(path)
        (tmp_path / "small.webp").write_bytes(thumbnail(path.read_bytes()))
        with Image.open(tmp_path / "small.webp") as opened:
            sizes.append(opened.size)
    assert sizes == [(96, 240), (400, 240), (480, 96)]
