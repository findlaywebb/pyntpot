"""A family's file is read as it is written, and a file that says something else is refused by name."""

from pathlib import Path

import pytest

from support.pictures import families, picture_path, read_family, thumbnail_path

_HEAD = 'title = "Night"\nplace = 2\nintro = "Dark ones."\n'
_MOON = '[[picture]]\nscript = "full_moon"\ntitle = "The Moon, full"\nalt = "A disc"\nhow = "One wash."\n'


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
    ],
)
def test_a_file_that_says_something_else_is_refused(tmp_path: Path, text: str, says: str) -> None:
    """The error names the file, and what is wrong in it."""
    with pytest.raises(ValueError, match=says) as refused:
        read_family(_file(tmp_path, text))
    assert str(refused.value).startswith("night.toml: ")
