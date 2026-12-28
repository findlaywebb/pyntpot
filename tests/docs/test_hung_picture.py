"""What is on a picture's page follows from what there is of it: a sheet at full size, stages, readings, words."""

import json
from dataclasses import replace

import pytest

from support.hung_frame import Gallery, picture_address
from support.hung_picture import Behind, picture_page, told
from support.hung_reader import Seen, absolute, stand_in_gallery
from support.painted import FullSize
from support.pictures import picture_path
from support.readings import Mark, Readings

_FULL = FullSize((1200, 900), ("paper_plate", "wash", "ink_lines", "inscribe"))
_READING = Readings(
    "Year",
    near=False,
    head=("Year", "Shillings"),
    marks=(
        Mark((0.1, 0.2, 0.2, 0.9), "1565: 41 shillings", ("1565", "41")),
        Mark((0.2, 0.1, 0.3, 0.9), "1570: none", ("1570", "")),
    ),
)


@pytest.fixture(scope="module")
def gallery() -> Gallery:
    """The repository's gallery."""
    return stand_in_gallery()


def _page(gallery: Gallery, full: FullSize | None = None, reading: Readings | None = None) -> str:
    """Return the page of the first picture with this behind it."""
    family = gallery.families[0]
    behind = Behind("main()\n", ("ink.wash",), full, reading)
    return picture_page(gallery, family, family.pictures[0], behind)


def test_with_nothing_painted_there_is_nothing_for_the_script(gallery: Gallery) -> None:
    """No data, no place kept for a slider, and the picture leads to its own file."""
    page = Seen(_page(gallery))
    assert "data" not in page.ids()
    assert "closer" not in page.classes()
    assert "--sliders:0" in str(page.named("article")[0]["style"])
    assert any(tag == "a" and target.endswith(".webp") for tag, target in page.leads())


def test_a_full_size_brings_the_close_view_and_the_stages(gallery: Gallery) -> None:
    """The script is given the sheet's size and each stage in words."""
    page = Seen(_page(gallery, _FULL))
    assert "closer" in page.classes()
    held = json.loads(page.held)
    assert (held["size"], held["tile"]) == ([1200, 900], 512)
    assert [stage["by"] for stage in held["stages"]] == list(_FULL.stages)
    assert held["stages"][0]["says"] == "the bare paper"


@pytest.mark.parametrize(
    ("wide", "full", "shape"),
    [
        (700, None, ["aside"]),
        (1300, None, ["aside", "flush"]),
        (1600, None, ["under", "flush"]),
        (1600, _FULL, ["aside", "flush"]),
        (2300, None, ["wide"]),
    ],
    ids=[
        "tall",
        "as-wide-as-its-place",
        "too-wide",
        "less-high-over-a-slider",
        "from-edge-to-edge",
    ],
)
def test_the_label_is_where_there_is_room(
    gallery: Gallery, wide: int, full: FullSize | None, shape: list[str]
) -> None:
    """On a laptop's first screen a picture has its label aside while that leaves it nearly as large."""
    family = gallery.families[0]
    path = picture_path(family, family.pictures[0])
    gallery = replace(gallery, sizes={**gallery.sizes, path: (wide, 1000)})
    classes = str(Seen(_page(gallery, full)).named("article")[0]["class"]).split()
    assert [each for each in classes if each not in ("picture", "closer")] == shape


@pytest.mark.parametrize(
    ("name", "says"),
    [("ChartLayers.ink", "the chart's pen lines"), ("a_new_one", "a change to the sheet")],
    ids=["a-chart's-part", "one-with-no-words-yet"],
)
def test_a_stage_is_said_in_words(gallery: Gallery, name: str, says: str) -> None:
    """Whatever name a stage was recorded under, what it says is true of it."""
    full = FullSize((1200, 900), ("paper_plate", name, "wash", "inscribe"))
    held = json.loads(Seen(_page(gallery, full)).held)
    assert held["stages"][1] == {"by": name, "says": says}


def test_fewer_than_four_stages_are_no_slider(gallery: Gallery) -> None:
    """Three stages are left out, and the close view is still there."""
    page = _page(gallery, FullSize((1200, 900), ("paper_plate", "wash", "ink_lines")))
    assert '"size"' in page
    assert '"stages"' not in page
    assert "--sliders:0" in page


def test_every_reading_is_in_a_table(gallery: Gallery) -> None:
    """A row for each mark, and a cell with no figure says so."""
    page = Seen(_page(gallery, reading=_READING))
    assert len(page.named("tr")) == 1 + len(_READING.marks)
    assert {"1565", "41", "1570", "none given"} <= set(page.text)
    assert "--sliders:1" in str(page.named("article")[0]["style"])


@pytest.mark.parametrize(
    ("letters", "lines"), [(36, 1), (37, 2), (90, 3)], ids=["one", "two", "three"]
)
def test_a_long_reading_has_its_lines_kept(gallery: Gallery, letters: int, lines: int) -> None:
    """The page says how many lines the longest reading takes on a phone, so that a shorter one moves nothing."""
    mark = _READING.marks[0]._replace(says="x" * letters)
    reading = replace(_READING, marks=(mark, *_READING.marks))
    assert f"--lines:{lines}" in _page(gallery, reading=reading)


def test_its_data_cannot_end_its_block(gallery: Gallery) -> None:
    """A reading with a closing tag in it stays inside the script's data."""
    mark = Mark((0.1, 0.1, 0.2, 0.2), "</script><b>", ("a", "b"))
    page = Seen(_page(gallery, reading=replace(_READING, marks=(mark,))))
    assert not page.named("b")


def test_its_words_keep_their_links(gallery: Gallery) -> None:
    """A link that MkDocs wrote for the family's page is a folder further up on the picture's."""
    family = gallery.families[0]
    how, data = told(gallery, family, family.pictures[0])
    assert 'href="../../../reference/ink/#pyntpot.ink.wash"' in how
    assert ("A list." in data) == bool(family.pictures[0].data)


def test_words_in_another_shape_are_refused(gallery: Gallery) -> None:
    """When the family's page no longer opens a picture's part as it did, the build stops and does not guess."""
    family = gallery.families[0]
    ident = f"{family.name}#{family.pictures[0].anchor}"
    words = {**gallery.words, ident: "<p>One wash.</p>"}
    with pytest.raises(ValueError, match="does not open with its picture"):
        told(replace(gallery, words=words), family, family.pictures[0])


def test_data_that_is_not_where_it_was_is_refused(gallery: Gallery) -> None:
    """A picture of data whose words have lost where the data came from stops the build."""
    family = gallery.families[0]
    picture = family.pictures[0].model_copy(update={"data": ""})
    with pytest.raises(ValueError, match="where its data came from"):
        told(gallery, family, picture)


def test_what_to_see_beside_it_is_there_with_its_reason(gallery: Gallery) -> None:
    """Each picture named under `beside` is shown with its reason as plain text, and leads to its own page."""
    family, other_family = gallery.families[0], gallery.families[-1]
    other = other_family.pictures[-1]
    picture = family.pictures[0].model_copy(update={"beside": {other.script: "Dark < light."}})
    page = Seen(picture_page(gallery, family, picture, Behind("main()\n", ())))
    assert "Dark < light." in page.text
    here = picture_address(family, picture)
    led = [absolute(target, here)[0] for tag, target in page.leads() if tag == "a"]
    assert picture_address(other_family, other) in led


def test_with_nothing_to_see_beside_it_there_is_no_heading(gallery: Gallery) -> None:
    """A picture with no `beside` has no part for it."""
    family = gallery.families[0]
    picture = family.pictures[0].model_copy(update={"beside": {}})
    page = picture_page(gallery, family, picture, Behind("main()\n", ()))
    assert "See beside it" not in page


def test_the_pictures_before_and_after_go_round(gallery: Gallery) -> None:
    """By the way to the next one, every picture is come to once, and then the first again."""
    family, picture = gallery.order()[-1]
    page = picture_page(gallery, family, picture, Behind("main()\n", ()))
    first = picture_address(*gallery.order()[0])
    ways = [each for each in Seen(page).named("a") if each.get("rel") == "next"]
    assert [absolute(str(each["href"]), picture_address(family, picture))[0] for each in ways] == [
        first
    ]
