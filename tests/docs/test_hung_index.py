"""The gallery's index has every picture in both its orders, and the words that typing looks for."""

from collections import Counter

import pytest

from support.hung_frame import BY_ROOM, PAINTED_WITH, Gallery, picture_address
from support.hung_index import by_room_page, painted_with_page
from support.hung_reader import Seen, absolute, stand_in_gallery
from support.pictures import slug

#: The pictures that a stand-in script of each kind was painted with, by turns.
_KINDS = (("ink.wash", "letters.inscribe"), ("ink.wash",), ())


@pytest.fixture(scope="module")
def gallery() -> Gallery:
    """The repository's gallery."""
    return stand_in_gallery()


@pytest.fixture(scope="module")
def painted(gallery: Gallery) -> dict[str, tuple[str, ...]]:
    """What each picture was painted with: two functions, one or none, by turns."""
    scripts = [picture.script for _, picture in gallery.order()]
    return {script: _KINDS[number % len(_KINDS)] for number, script in enumerate(scripts)}


def _counted(page: str, address: str) -> Counter[str]:
    """Return how often each page is led to from a small picture's link."""
    seen = Seen(page)
    places = [number for number, (name, _) in enumerate(seen.tags) if name == "li"]
    after = [seen.tags[number + 1][1] for number in places if "data-find" in seen.tags[number][1]]
    return Counter(absolute(str(link["href"]), address)[0] for link in after)


def test_by_room_has_each_picture_once(
    gallery: Gallery, painted: dict[str, tuple[str, ...]]
) -> None:
    """In the order they hang, under a heading for each room."""
    page = by_room_page(gallery, painted)
    assert _counted(page, BY_ROOM) == Counter(picture_address(*held) for held in gallery.order())
    assert {slug(family.title) for family in gallery.families} <= set(Seen(page).ids())


def test_by_what_it_was_painted_with_has_each_picture_under_each(
    gallery: Gallery, painted: dict[str, tuple[str, ...]]
) -> None:
    """A picture is once under each function it was painted with, and one with none is in the last group."""
    page = painted_with_page(gallery, painted)
    expected = Counter(
        {
            picture_address(family, picture): max(1, len(painted[picture.script]))
            for family, picture in gallery.order()
        }
    )
    assert _counted(page, PAINTED_WITH) == expected
    assert Seen(page).ids()[-3:] == ["letters.inscribe", "ink.wash", "the-rest"]


def test_with_all_pictures_in_a_group_there_is_no_last_group(gallery: Gallery) -> None:
    """The group of the rest is there only when a picture is in it."""
    painted = {picture.script: ("ink.wash",) for _, picture in gallery.order()}
    assert "the-rest" not in Seen(painted_with_page(gallery, painted)).ids()


def test_a_function_leads_to_the_reference(
    gallery: Gallery, painted: dict[str, tuple[str, ...]]
) -> None:
    """Its heading has a link to where the site describes it."""
    led = [target for _, target in Seen(painted_with_page(gallery, painted)).leads()]
    assert "../../reference/ink/#pyntpot.ink.wash" in led


def test_typing_finds_a_picture_by_all_that_is_said_of_it(
    gallery: Gallery, painted: dict[str, tuple[str, ...]]
) -> None:
    """Its title, its label, its room and what it was painted with, in small letters."""
    family, picture = gallery.order()[0]
    labelled = picture.model_copy(update={"label": "Chalk on SLATE"})
    room = family.model_copy(
        update={
            "pictures": tuple(labelled if each == picture else each for each in family.pictures)
        }
    )
    held = Gallery((room,), gallery.sizes, gallery.words)
    page = Seen(by_room_page(held, painted))
    words = next(str(each["data-find"]) for each in page.named("li") if "data-find" in each)
    for said in (picture.title, "chalk on slate", family.title, "wash inscribe"):
        assert said.lower() in words
