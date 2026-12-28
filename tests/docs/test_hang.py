"""A room is hung by its family's `hang`, and what that leaves out by a rule, so every picture is on a wall."""

from pathlib import Path

import pytest

from support.hang import Detail, Hung, details, walls
from support.pictures import Family, Picture, families


def _family(*scripts: str, hang: list[list[str]] | None = None) -> Family:
    """Return a family of these pictures, hung as given."""
    pictures = tuple(
        Picture(script=script, title=script.title(), alt="A mark", how="One wash.")
        for script in scripts
    )
    return Family(name="marks", title="M", place=1, intro="I", pictures=pictures, hang=hang or [])


def _named(family: Family, ratios: dict[str, float]) -> list[list[str]]:
    """Return a room's walls by their pictures' scripts, a detail with an `@` after it."""
    return [
        [hung.picture.script + ("@" if hung.spot else "") for hung in wall]
        for wall in walls(family, ratios)
    ]


class TestTheRule:
    """How pictures hang that nobody has placed, by their width over their height."""

    @pytest.mark.parametrize(
        ("ratios", "hung"),
        [
            ({"a": 1.6, "b": 1.0}, [["a"], ["b"]]),
            ({"a": 0.7, "b": 1.4, "c": 0.8, "d": 0.9}, [["a", "c", "d"], ["b"]]),
            ({"a": 0.7, "b": 1.2, "c": 1.5, "d": 1.6}, [["a", "c"], ["b"], ["d"]]),
            ({"a": 1.4, "b": 1.3, "c": 0.7}, [["a", "c"], ["b"]]),
            ({"a": 1.55, "b": 1.55}, [["a", "b"]]),
        ],
        ids=[
            "a-wide-one-alone",
            "three-tall-ones-together",
            "a-tall-one-with-the-most-unlike-that-is-not-wide",
            "a-broad-one-with-a-tall-one",
            "just-not-wide",
        ],
    )
    def test_pictures_hang_by_their_shape(
        self, ratios: dict[str, float], hung: list[list[str]]
    ) -> None:
        """A wide one hangs alone, three tall ones together, and otherwise two of the most unlike shapes."""
        assert _named(_family(*ratios), ratios) == hung

    def test_it_follows_what_was_hung_by_hand(self) -> None:
        """The walls given come first and as they are, and a picture shown only by a detail is still to be hung whole."""
        family = _family("a", "b", "c", hang=[["c"], ["a@.2,.3"]])
        assert _named(family, {"a": 1.0, "b": 1.6, "c": 1.0}) == [["c"], ["a@"], ["a"], ["b"]]


def test_every_picture_of_the_gallery_is_hung_whole_once() -> None:
    """Whatever the families' files say, each room has each of its pictures on one wall, and at most three things to a wall."""
    for family in families():
        room = walls(family, {picture.script: 1.0 for picture in family.pictures})
        whole = [hung.picture.script for wall in room for hung in wall if hung.spot is None]
        assert sorted(whole) == sorted(picture.script for picture in family.pictures)
        assert all(1 <= len(wall) <= 3 for wall in room)


def test_a_detail_beside_its_picture_is_the_smaller_kind() -> None:
    """A detail knows its spot, and whether it has its wall to itself."""
    family = _family("a", "b", hang=[["a", "a@.5,.25"], ["b@0,1"]])
    assert walls(family, {"a": 1.0, "b": 1.0})[0] == (
        Hung(family.pictures[0]),
        Hung(family.pictures[0], (0.5, 0.25)),
    )
    assert details(family) == {
        "a": Detail(spot=(0.5, 0.25), alone=False),
        "b": Detail(spot=(0.0, 1.0), alone=True),
    }


@pytest.mark.parametrize(
    ("detail", "size", "box"),
    [
        (Detail((0.5, 0.5), alone=True), (3000, 2000), (600, 620, 2400, 1380)),
        (Detail((0.5, 0.5), alone=False), (3000, 2000), (960, 550, 2040, 1450)),
        (Detail((0.0, 1.0), alone=True), (3000, 2000), (0, 1240, 1800, 2000)),
        (Detail((0.9, 0.1), alone=False), (1000, 700), (0, 0, 1000, 700)),
    ],
    ids=["alone", "in-company", "at-a-corner", "on-a-small-sheet"],
)
def test_a_detail_is_cut_about_its_spot(
    detail: Detail, size: tuple[int, int], box: tuple[int, int, int, int]
) -> None:
    """The box has the spot at its middle, stays on the sheet, and is no larger than the sheet."""
    assert detail.box(size) == box


def test_a_new_picture_needs_no_word_of_the_hang(tmp_path: Path) -> None:
    """A family's file with none of the new keys is hung whole."""
    entry = '[[picture]]\nscript = "{0}"\ntitle = "{0}"\nalt = "A mark"\nhow = "One wash."\n'
    (tmp_path / "marks.toml").write_text(
        'title = "Marks"\nplace = 1\nintro = "I"\n' + entry.format("one") + entry.format("two")
    )
    (family,) = families(tmp_path)
    assert _named(family, {"one": 1.0, "two": 1.0}) == [["one", "two"]]
