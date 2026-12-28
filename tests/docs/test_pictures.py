"""The gallery is whole: scripts, entries, files and pages agree, and it weighs what it may.

The registry is the families' files in `examples/pictures/` (`support.pictures`). Each entry has its
script, its picture and its thumbnail, each spot of a hang its detail and each room its lettered name; no
script, file or data file is left over; the pages and the nav are what the entries make; and every file,
family and the gallery keep to their budgets (ADRs 0115 and 0120). None
of it paints: `tests/golden/test_pictures.py` pins the pictures to their scripts, by the block means
that each file is held to here, loosely.
"""

import ast
import io
import sys
from collections import Counter
from pathlib import Path

import pytest
from golden.make_pictures import thumbnail
from PIL import Image

from support.block_means import FILE_BOUND, as_png, block_means, furthest_block
from support.hang import details
from support.picture_pages import REGENERATE, pages, with_nav
from support.pictures import (
    DETAIL_BYTES,
    FAMILY_BYTES,
    GALLERY_BYTES,
    GALLERY_DIR,
    LETTERING_BYTES,
    MEANS_DIR,
    PICTURE_BYTES,
    PICTURES_DIR,
    THUMBNAIL_BYTES,
    Family,
    detail_path,
    families,
    lettering_path,
    means_path,
    picture_path,
    thumbnail_path,
)
from support.site_pages import MKDOCS

_FAMILIES = families()
_PICTURES = [(family, picture) for family in _FAMILIES for picture in family.pictures]
_DATA = PICTURES_DIR / "data"
_ROOMS = [family for family in _FAMILIES if family.pictures]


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


def test_no_file_there_has_a_name_python_uses() -> None:
    """No picture and no helper hides a module of Python's from the scripts beside it, as a `calendar.py` would."""
    assert not {path.stem for path in PICTURES_DIR.glob("*.py")} & sys.stdlib_module_names


def _files(folder: Path) -> set[str]:
    """Return every file under a folder, by its path there."""
    return {path.relative_to(folder).as_posix() for path in folder.rglob("*") if path.is_file()}


def _details(family: Family) -> list[str]:
    """Return the paths of the details a family's hang has."""
    spotted = details(family)
    return [detail_path(family, each) for each in family.pictures if each.script in spotted]


def test_the_gallery_holds_its_pictures_its_pages_and_nothing_else() -> None:
    """The files are each picture, thumbnail, hung detail, room's name and page, and each picture's kept means."""
    made = {path(*entry) for entry in _PICTURES for path in (picture_path, thumbnail_path)}
    made |= {path for family in _FAMILIES for path in _details(family)}
    made |= {lettering_path(family) for family in _ROOMS}
    assert _files(GALLERY_DIR) == made | set(pages(_FAMILIES))
    assert _files(MEANS_DIR) == {means_path(*entry) for entry in _PICTURES}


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
    """No picture, thumbnail, detail, name or family weighs more than it may, nor does the gallery."""
    total = 0
    for family in _FAMILIES:
        weights = {
            path(family, picture): (_weight(path(family, picture)), most)
            for picture in family.pictures
            for path, most in ((picture_path, PICTURE_BYTES), (thumbnail_path, THUMBNAIL_BYTES))
        }
        weights |= {path: (_weight(path), DETAIL_BYTES) for path in _details(family)}
        over = {path: weight for path, (weight, most) in weights.items() if weight > most}
        assert not over, f"over budget: {over}: lower the quality, then the width"
        weighs = sum(weight for weight, _ in weights.values())
        assert weighs <= FAMILY_BYTES, f"{family.name} weighs {weighs}"
        total += weighs
    names = {lettering_path(family): _weight(lettering_path(family)) for family in _ROOMS}
    heavy = {path: weight for path, weight in names.items() if weight > LETTERING_BYTES}
    assert not heavy, f"over budget: {heavy}"
    assert total + sum(names.values()) <= GALLERY_BYTES


@pytest.mark.parametrize("family", _ROOMS, ids=[family.name for family in _ROOMS])
def test_each_rooms_name_says_its_title(family: Family) -> None:
    """A room's name was lettered from the title the family has now."""
    with Image.open(GALLERY_DIR / lettering_path(family)) as opened:
        assert opened.info.get("xmp") == family.title.encode(), f"run {REGENERATE}"


@pytest.mark.parametrize(
    ("family", "picture"), _PICTURES, ids=[picture.name for _, picture in _PICTURES]
)
def test_each_file_is_of_the_picture_its_block_means_are_of(family, picture) -> None:
    """The committed picture is near its kept means, its thumbnail is made from it, and it is no wider than its entry says."""
    committed = (GALLERY_DIR / picture_path(family, picture)).read_bytes()
    kept = (MEANS_DIR / means_path(family, picture)).read_bytes()
    with Image.open(io.BytesIO(committed)) as opened:
        assert opened.width <= picture.width
        assert furthest_block(opened, kept) <= FILE_BOUND
    with (
        Image.open(io.BytesIO(thumbnail(committed))) as fresh,
        Image.open(GALLERY_DIR / thumbnail_path(family, picture)) as small,
    ):
        assert furthest_block(small, as_png(block_means(fresh))) <= FILE_BOUND


def _is_data(path: str) -> bool:
    """Return whether a file under `data/` holds data, and is not a note, a licence or the script that made it."""
    name = Path(path).name
    return not (name.startswith("LICENSE") or name.endswith((".md", ".py", ".pyc")))


def test_every_data_file_is_read_by_a_picture_that_says_whose_it_is() -> None:
    """The data files are the ones the entries read, each of which has a data line, and none is left over."""
    read = {path for _, picture in _PICTURES for path in picture.reads}
    assert read == {path for path in _files(_DATA) if _is_data(path)}
