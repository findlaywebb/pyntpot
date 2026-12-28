"""The gallery's script and style agree with its pages, stay small and ask nothing of another site."""

import re

import pytest

from support.hung_index import by_room_page
from support.hung_picture import Behind, picture_page
from support.hung_reader import Attributes, Seen, stand_in_gallery
from support.hung_rooms import front_page
from support.painted import FullSize
from support.site_pages import DOCS

_SCRIPT = DOCS / "javascripts" / "hung-gallery.js"
_STYLE = DOCS / "stylesheets" / "hung-gallery.css"
_PART = re.compile(r"\[(?P<attribute>[\w-]+)\]|\.(?P<cls>[\w-]+)|#(?P<ident>[\w-]+)|(?P<tag>\w+)")


@pytest.fixture(scope="module")
def tags() -> list[tuple[str, Attributes]]:
    """Every tag of a first page, an index and the page of a picture that is painted at full size."""
    gallery = stand_in_gallery()
    family, picture = gallery.order()[0]
    full = FullSize((1200, 900), ("paper_plate", "wash", "ink_lines", "inscribe"))
    pages = (
        front_page(gallery),
        by_room_page(gallery, {each.script: () for _, each in gallery.order()}),
        picture_page(gallery, family, picture, Behind("main()\n", (), full)),
    )
    return [tag for page in pages for tag in Seen(page).tags]


def _has(tag: tuple[str, Attributes], simple: str) -> bool:
    """Return whether a tag is what a selector with no space in it names."""
    name, attributes = tag
    return all(
        (not part["attribute"] or part["attribute"] in attributes)
        and (not part["cls"] or part["cls"] in str(attributes.get("class")).split())
        and (not part["ident"] or part["ident"] == attributes.get("id"))
        and (not part["tag"] or part["tag"] == name)
        for part in _PART.finditer(simple)
    )


def test_what_the_script_looks_for_the_pages_have(tags: list[tuple[str, Attributes]]) -> None:
    """Each selector in the script names something that a page is written with."""
    selectors = set(re.findall(r"\$\$?\('([^']+)'", _SCRIPT.read_text(encoding="utf-8")))
    assert len(selectors) > 8
    for selector in selectors:
        for simple in re.sub(r":not\([^)]*\)", "", selector).split():
            assert any(_has(tag, simple) for tag in tags), selector


def test_the_script_is_small() -> None:
    """It is under 20,000 bytes, with no library in it."""
    assert _SCRIPT.stat().st_size < 20_000


def test_neither_asks_anything_of_another_site() -> None:
    """No address of another site is in the script or the style."""
    for path in (_SCRIPT, _STYLE):
        assert not re.search(r"(https?:)?//[\w-]+\.\w", path.read_text(encoding="utf-8")), path.name


def test_nothing_is_set_to_move() -> None:
    """The style has no transition and no animation, whether or not a visitor asked for less motion."""
    style = re.sub(r"/\*.*?\*/", "", _STYLE.read_text(encoding="utf-8"), flags=re.DOTALL)
    assert not re.search(r"transition|animation|@keyframes|(?<!over)scroll-behavior", style)


def test_every_file_a_style_asks_for_is_in_docs() -> None:
    """Each file that a style sheet of the site names is there as it is written, before any build."""
    for style in sorted((DOCS / "stylesheets").glob("*.css")):
        asked = re.findall(r'url\("([^"]+)"\)', style.read_text(encoding="utf-8"))
        assert asked, style.name
        assert [each for each in asked if not (style.parent / each).is_file()] == [], style.name
