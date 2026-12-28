"""A family's file is read as it is written, and a file that says something else is refused by name."""

from pathlib import Path

import pytest

from support.pictures import (
    Piece,
    detail_path,
    families,
    lettering_path,
    picture_path,
    read_family,
    read_piece,
    thumbnail_path,
)

_HEAD = 'title = "Night"\nplace = 2\nintro = "Dark ones."\n'
_MOON = '[[picture]]\nscript = "full_moon"\ntitle = "The Moon, full"\nalt = "A disc"\nhow = "One wash."\n'
_STAR = _MOON.replace("full_moon", "one_star").replace("The Moon, full", "A star")


def _file(folder: Path, text: str, name: str = "night") -> Path:
    """Write a family's file and return it."""
    path = folder / f"{name}.toml"
    path.write_text(text, encoding="utf-8")
    return path


def test_an_entry_says_what_it_must_and_takes_the_rest_as_given(tmp_path: Path) -> None:
    """The five keys an entry needs are enough: no data, 1,280 pixels, quality 82, and paths from its script."""
    family = read_family(_file(tmp_path, _HEAD + _MOON))
    assert (family.name, family.title, family.intro) == ("night", "Night", "Dark ones.")
    (moon,) = family.pictures
    assert (moon.data, moon.reads, moon.width, moon.quality) == ("", [], 1280, 82)
    assert picture_path(family, moon) == "night/full-moon.webp"
    assert thumbnail_path(family, moon) == "night/thumbnails/full-moon.webp"
    assert moon.anchor == "the-moon-full"
    assert (family.hang, family.front, moon.label, moon.beside) == ([], 3, "", {})


def test_a_family_says_how_its_room_is_hung(tmp_path: Path) -> None:
    """The walls, how many hang on the first page, a label and what to see beside a picture are read as they are written."""
    hung = 'hang = [["one_star"], ["full_moon", "full_moon@.47,.52"]]\nfront = 1\n'
    seen = 'label = "Ink, 1609"\n[picture.beside]\none_star = "The same black."\n'
    family = read_family(_file(tmp_path, _HEAD + hung + _STAR + _MOON + seen))
    assert family.hang == [["one_star"], ["full_moon", "full_moon@.47,.52"]]
    assert family.front == 1
    moon = family.pictures[1]
    assert (moon.label, moon.beside) == ("Ink, 1609", {"one_star": "The same black."})
    assert detail_path(family, moon) == "night/details/full-moon.webp"
    assert lettering_path(family) == "lettering/night.webp"


@pytest.mark.parametrize(
    ("text", "piece"),
    [
        ("full_moon", Piece("full_moon", None)),
        ("full_moon@.47,.52", Piece("full_moon", (0.47, 0.52))),
        ("full_moon@0,1", Piece("full_moon", (0.0, 1.0))),
        ("full_moon@0.5,1.0", Piece("full_moon", (0.5, 1.0))),
    ],
    ids=["whole", "a-spot", "a-corner", "with-a-nought"],
)
def test_a_piece_is_a_picture_or_a_spot_on_one(text: str, piece: Piece) -> None:
    """A piece in a hang is a script, or a script and a spot in shares of the sheet."""
    assert read_piece(text) == piece


def test_a_picture_beside_another_is_in_some_family(tmp_path: Path) -> None:
    """What to see beside a picture may be in another room, and is refused when it is in none."""
    beside = '[picture.beside]\none_star = "The same black."\n'
    _file(tmp_path, _HEAD + _MOON + beside)
    with pytest.raises(ValueError, match=r"night\.toml: full_moon .*one_star"):
        families(tmp_path)
    _file(tmp_path, _HEAD.replace("Night", "Stars") + _STAR, "stars")
    assert [family.name for family in families(tmp_path)] == ["night", "stars"]


def test_the_families_run_by_place_and_then_by_name(tmp_path: Path) -> None:
    """The gallery's order is the files' own, so a new family takes no other file."""
    for name, place in (("a", 9), ("c", 1), ("b", 1)):
        _file(tmp_path, f'title = "T"\nplace = {place}\nintro = "I"\n', name)
    assert [family.name for family in families(tmp_path)] == ["b", "c", "a"]


@pytest.mark.parametrize(
    ("text", "says"),
    [
        (_HEAD + _MOON + "widht = 900\n", "widht"),
        (_HEAD + _MOON.replace('alt = "A disc"\n', ""), "alt"),
        (_HEAD + _MOON.replace('"A disc"', '" "'), "alt"),
        (_HEAD + _MOON.replace('"A disc"', '"A disc\\nin two lines"'), "alt"),
        (_HEAD + _MOON.replace("full_moon", "full-moon.py"), "script"),
        (_HEAD + _MOON + "width = 2200\n", "width"),
        (_HEAD + _MOON.replace("full_moon", "calendar"), "calendar"),
        (_HEAD + _MOON + 'reads = ["moon.npz"]\n', "moon.npz"),
        (_HEAD + _MOON + _MOON, "full_moon"),
        (_HEAD + _MOON + _MOON.replace("full_moon", "moon").replace(",", ""), "the-moon-full"),
        (_HEAD.replace("Night", "Night: dark") + _MOON, "title"),
        (_MOON, "place"),
        ("title = ", "night.toml"),
        (_HEAD + 'hang = [["one_star"]]\n' + _MOON, "one_star"),
        (_HEAD + 'hang = [["full_moon"], ["full_moon"]]\n' + _MOON, "full_moon"),
        (_HEAD + 'hang = [["full_moon@.1,.1", "full_moon@.2,.2"]]\n' + _MOON, "full_moon"),
        (_HEAD + 'hang = [["full_moon@.5"]]\n' + _MOON, "hang"),
        (_HEAD + 'hang = [["full_moon@.5,1.2"]]\n' + _MOON, "hang"),
        (_HEAD + "hang = [[]]\n" + _MOON, "hang"),
        (
            _HEAD
            + 'hang = [["full_moon", "full_moon@0,0", "one_star", "one_star@0,0"]]\n'
            + _MOON
            + _STAR,
            "hang",
        ),
        (_HEAD + "front = 0\n" + _MOON, "front"),
        (_HEAD + _MOON + '[picture.beside]\nfull_moon = "Itself."\n', "full_moon"),
        (_HEAD + _MOON + '[picture.beside]\na = "1"\nb = "2"\nc = "3"\nd = "4"\n', "beside"),
        (_HEAD + _MOON.replace("full_moon", "details"), "details"),
    ],
    ids=[
        "an-unknown-key",
        "no-alt-text",
        "blank-alt-text",
        "alt-text-of-two-lines",
        "a-file-name-for-a-script",
        "wider-than-a-page-needs",
        "a-module-of-pythons",
        "data-of-no-one",
        "one-script-twice",
        "one-address-twice",
        "a-colon-in-the-nav",
        "no-family",
        "not-toml",
        "a-stranger-hung",
        "one-picture-hung-twice",
        "two-details-of-one-picture",
        "half-a-spot",
        "a-spot-off-the-sheet",
        "a-bare-wall",
        "four-things-on-a-wall",
        "nothing-on-the-first-page",
        "a-picture-beside-itself",
        "four-beside-one",
        "a-name-the-pages-use",
    ],
)
def test_a_file_that_says_something_else_is_refused(tmp_path: Path, text: str, says: str) -> None:
    """The error names the file, and what is wrong in it."""
    with pytest.raises(ValueError, match=says) as refused:
        read_family(_file(tmp_path, text))
    assert str(refused.value).startswith("night.toml: ")


@pytest.mark.parametrize("name", ["by-room", "painted-with", "lettering"])
def test_a_family_with_an_address_that_is_taken_is_refused(tmp_path: Path, name: str) -> None:
    """The gallery's other pages and its rooms' names have addresses that no room may have."""
    with pytest.raises(ValueError, match=name):
        read_family(_file(tmp_path, _HEAD + _MOON, name))
