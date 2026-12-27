"""The gallery is whole: scripts, entries, files and pages agree, and it weighs what it may.

The registry is the families' files in `examples/pictures/` (`support.pictures`). Each entry has its
script, its picture and its thumbnail; no script, file or data file is left over; the pages and the nav are
what the entries make; and every file, family and the gallery keep to their budgets (ADR 0115). None
of it paints: `tests/golden/test_pictures.py` pins the pictures to their scripts.
"""

import ast
from collections import Counter
from pathlib import Path

import pytest
from golden.make_pictures import thumbnail
from PIL import Image

from support.lossy import same_picture
from support.picture_pages import REGENERATE, pages, with_nav
from support.pictures import (
    FAMILY_BYTES,
    GALLERY_BYTES,
    GALLERY_DIR,
    PICTURE_BYTES,
    PICTURES_DIR,
    THUMBNAIL_BYTES,
    families,
    picture_path,
    thumbnail_path,
)
from support.site_pages import MKDOCS

_FAMILIES = families()
_PICTURES = [(family, picture) for family in _FAMILIES for picture in family.pictures]
_DATA = PICTURES_DIR / "data"


def _paints(script: Path) -> bool:
    """Return whether a file has a `main` of its own, as a picture's script has and a helper has not."""
    body = ast.parse(script.read_text(encoding="utf-8")).body
    return any(isinstance(node, ast.FunctionDef) and node.name == "main" for node in body)


def _weight(path: str) -> int:
    """Return the size of a file of the gallery, in bytes."""
    return (GALLERY_DIR / path).stat().st_size


def test_every_script_that_paints_is_in_one_familys_file_once() -> None:
    """A script in `examples/pictures/` with a `main` has one entry in the gallery, and an entry has its script."""
    scripts = Counter(picture.script for _, picture in _PICTURES)
    assert scripts == Counter(path.stem for path in PICTURES_DIR.glob("*.py") if _paints(path))


def test_the_gallery_holds_its_pictures_its_pages_and_nothing_else() -> None:
    """The files under `docs/pictures/` are each picture, each thumbnail and each generated page."""
    found = {p.relative_to(GALLERY_DIR).as_posix() for p in GALLERY_DIR.rglob("*") if p.is_file()}
    made = {path(*entry) for entry in _PICTURES for path in (picture_path, thumbnail_path)}
    assert found == made | set(pages(_FAMILIES))


def test_the_pages_and_the_nav_are_what_the_entries_make() -> None:
    """Every generated page, and the nav's lines, match the families' files."""
    stale = [
        name
        for name, text in pages(_FAMILIES).items()
        if (GALLERY_DIR / name).read_text(encoding="utf-8") != text
    ]
    config = MKDOCS.read_text(encoding="utf-8")
    assert not stale, f"stale pages {stale}: run {REGENERATE}"
    assert with_nav(config, _FAMILIES) == config, f"the nav is stale: run {REGENERATE}"


def test_every_file_family_and_the_gallery_are_within_budget() -> None:
    """No picture, thumbnail or family weighs more than it may, nor does the gallery."""
    total = 0
    for family in _FAMILIES:
        weights = {
            path(family, picture): (_weight(path(family, picture)), most)
            for picture in family.pictures
            for path, most in ((picture_path, PICTURE_BYTES), (thumbnail_path, THUMBNAIL_BYTES))
        }
        over = {path: weight for path, (weight, most) in weights.items() if weight > most}
        assert not over, f"over budget: {over}: lower the quality, then the width"
        weighs = sum(weight for weight, _ in weights.values())
        assert weighs <= FAMILY_BYTES, f"{family.name} weighs {weighs}"
        total += weighs
    assert total <= GALLERY_BYTES


@pytest.mark.parametrize(
    ("family", "picture"), _PICTURES, ids=[picture.name for _, picture in _PICTURES]
)
def test_each_thumbnail_is_its_picture_made_small(family, picture) -> None:
    """A thumbnail is made from the committed picture, and the picture is no wider than its entry says."""
    committed = (GALLERY_DIR / picture_path(family, picture)).read_bytes()
    small = (GALLERY_DIR / thumbnail_path(family, picture)).read_bytes()
    assert same_picture(thumbnail(committed), small, exact=False)
    with Image.open(GALLERY_DIR / picture_path(family, picture)) as opened:
        assert opened.width <= picture.width


def test_every_data_file_is_named_in_the_data_readme() -> None:
    """Each file the pictures read has its row in `data/README.md`, which gives its source and licence."""
    readme = (_DATA / "README.md").read_text(encoding="utf-8")
    kept = (path.name for path in _DATA.iterdir() if path.is_file() and path.name != "README.md")
    assert not [name for name in kept if f"`{name}`" not in readme]
