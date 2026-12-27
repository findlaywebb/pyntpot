"""How much one drawing may ask for: a small file that asks for hours, or for all the memory, is refused.

Each is a file a little past its limit, beside one that is not.
"""

from pathlib import Path

import pytest

from pyntpot.ink import read_svg

from support.svg import drawing, read_body

SQUARE = '<path d="M 0 0 h 9 v 9 z"/>'
STROKED = 'fill="none" stroke="black" stroke-width="2"'
#: A curve of many points, on a canvas so far off that they are all one point.
LOST = '<path d="M0 0C0 {0} {0} 0 0 0" transform="translate(1e40 1e40)"/>'


def refusal(tmp_path: Path, body: str) -> str:
    """The message a drawing is refused with, without the file's name."""
    with pytest.raises(ValueError) as caught:
        read_body(tmp_path, body)
    return str(caught.value).removeprefix(f"{tmp_path / 'drawing.svg'}, ")


def nested(opening: str, deep: int, inside: str = SQUARE) -> str:
    """So many of an element, each inside the one before."""
    return opening * deep + inside + "</g>" * deep


def handed_on(times: int) -> str:
    """A square that is copied by a `use` that is copied by a `use`, and so on."""
    chain = "".join(f'<use id="u{n}" href="#u{n - 1}"/>' for n in range(1, times))
    return f'<defs><rect id="u0" width="9" height="9"/>{chain}</defs><use href="#u{times - 1}"/>'


class TestDepth:
    """Things inside things."""

    def test_named_groups_go_a_hundred_deep(self, tmp_path: Path) -> None:
        """Each is held by every shape in it, so a hundred and one of them are refused."""
        (shape,) = read_body(tmp_path, nested('<g id="a">', 100))
        assert len(shape.groups) == 100
        found = "line 1: more than 100 named groups are inside one another"
        assert refusal(tmp_path, nested('<g class="a">', 101)) == found

    def test_a_group_with_no_name_is_not_counted(self, tmp_path: Path) -> None:
        """Nothing holds it once it is closed, so the hundred may stand among thousands."""
        (shape,) = read_body(tmp_path, nested('<g><g id="a"><g>', 100, SQUARE + "</g>" * 200))
        assert len(shape.groups) == 100

    def test_a_copy_of_a_copy_goes_a_hundred_deep(self, tmp_path: Path) -> None:
        """A `use` of a `use` and so on, a hundred of them, is one square; one more is refused."""
        assert len(read_body(tmp_path, handed_on(100))) == 1
        found = "line 1: more than 100 of <use> are inside one another"
        assert refusal(tmp_path, handed_on(101)) == found


class TestPoints:
    """What an outline and its dashes come to."""

    def test_points_that_are_not_kept_count(self, tmp_path: Path) -> None:
        """An outline so far off that it comes to one point has been flattened all the same."""
        few, many = LOST.format("1e9"), LOST.format("3.6e10")
        assert read_body(tmp_path, few) == []
        found = "line 1: the drawing needs more than 1000000 points at this tolerance"
        assert refusal(tmp_path, few * 2 + many) == found

    @pytest.mark.parametrize(
        ("line", "dashes", "refused"),
        [
            ('d="M5 50h90"', "0.001", True),
            ('d="M5 50h90"', "0.0002 0.0000001", True),
            ('d="M5 50h90"', "0 1e-320", True),
            (f'd="{"M5 50h1" * 100}"', "1 " * 10_001, True),
            ('d="M5 50h90"', "0.001 5", False),
            ('d="M5 50h90"', "0.01", False),
        ],
        ids=["fine", "finer", "none", "a long pattern", "apart", "enough"],
    )
    def test_dashes_are_counted_before_they_are_cut(
        self, tmp_path: Path, line: str, dashes: str, *, refused: bool
    ) -> None:
        """Each is two points or more, and a line has all the pattern's lengths looked at."""
        body = f'<path {line} {STROKED} stroke-dasharray="{dashes}"/>' * (12 if refused else 2)
        if refused:
            found = "line 1: the drawing's dashes need more than 1000000 points"
            assert refusal(tmp_path, body) == found
        else:
            assert len(read_body(tmp_path, body)) == 2


class TestStrokes:
    """A stroke is walked from end to end, on the canvas and off it."""

    def test_a_stroke_does_not_run_on_off_the_canvas(self, tmp_path: Path) -> None:
        """A million pixels of a line may be out of sight; a fill, which is not walked, is not held to that."""
        far = '<path d="M50 50H{0}V60" {1}/>'
        assert len(read_body(tmp_path, far.format("500000", STROKED))) == 1
        assert len(read_body(tmp_path, far.format("1e9", 'fill="black"'))) == 1
        found = "line 1: a stroke runs more than 1000000 pixels off the canvas"
        for end in ("1000200", "1e300"):
            assert refusal(tmp_path, far.format(end, STROKED)) == found

    @pytest.mark.parametrize("way", ["H", "V"])
    @pytest.mark.parametrize("end", ["-1000200", "1000300", "-1e300"])
    def test_a_stroke_is_followed_off_every_side(self, tmp_path: Path, way: str, end: str) -> None:
        """To the left and up as to the right and down, and as far off as it goes on to come back."""
        body = f'<path d="M50 50{way}{end}" {STROKED}/>'
        assert "a stroke runs more than 1000000 pixels off" in refusal(tmp_path, body)
        body = f'<path d="M50 50{way}{"-" * end.startswith("-")}510000{way}50" {STROKED}/>'
        assert "a stroke runs more than 1000000 pixels off" in refusal(tmp_path, body)

    @pytest.mark.parametrize("across", [-1, 0, 50, 100, 101])
    def test_a_line_along_an_edge_is_on_the_canvas(self, tmp_path: Path, across: int) -> None:
        """Or beside it: an upright and a level line are read wherever they lie."""
        d = f"M{across} 0V100M0 {across}H100"
        assert len(read_body(tmp_path, f'<path d="{d}" {STROKED}/>')) == 1

    @pytest.mark.parametrize("size", [100, 3000])
    def test_a_canvas_is_crossed_only_so_often(self, tmp_path: Path, size: int) -> None:
        """Strokes twenty thousand times as long as the canvas is wide are read, at any size, and no more."""
        zigzag = f'<path id="a" d="M0 0{"H100H0" * 250}" {STROKED}/>'
        path = tmp_path / "zigzag.svg"
        path.write_text(drawing(f"<defs>{zigzag}</defs>{'<use href="#a"/>' * 40}"))
        assert len(read_svg(path, w=size, h=size)) == 40
        path.write_text(drawing(f"<defs>{zigzag}</defs>{'<use href="#a"/>' * 41}"))
        found = f"the drawing's strokes are more than {20_000 * size} pixels long"
        with pytest.raises(ValueError, match=found):
            read_svg(path, w=size, h=size)

    def test_a_stroke_is_no_wider_than_the_canvas_is_across_and_down(self, tmp_path: Path) -> None:
        """One 200 pixels wide covers a canvas of 100 by 100 wherever it crosses it."""
        line = '<path d="M5 50h90" stroke="black" stroke-width="{}"/>'
        assert len(read_body(tmp_path, line.format(200))) == 1
        found = "line 1: a stroke is 201 pixels wide on a canvas of 100 by 100"
        assert refusal(tmp_path, line.format(201)) == found


class TestText:
    """What is read again for every copy."""

    def test_what_copies_have_to_read_again_is_counted(self, tmp_path: Path) -> None:
        """A path of a million spaces draws nothing, and is refused once it has been read a hundred times."""
        path = f'<path id="a" d="{" " * 1_000_000}"/>'
        assert read_body(tmp_path, f"<defs>{path}</defs>" + '<use href="#a"/>' * 10) == []
        twenty = f'<g id="b">{'<use href="#a"/>' * 20}</g>'
        found = "line 1: <use> has more than 100000000 characters read again"
        assert refusal(tmp_path, path + twenty + '<use href="#b"/>' * 5) == found


class TestRules:
    """How often a rule is held against an element."""

    def test_rules_for_everything_are_tested_so_often(self, tmp_path: Path) -> None:
        """Ten thousand rules for `*` by a hundred kinds of element are a million; one kind more is refused."""
        kinds = [f'<g class="k{n}"/>' for n in range(200)]
        ruled = "".join(f".k{n}{{}}" for n in range(200)) + "*," * 9_799 + "*{fill:red}"
        assert read_body(tmp_path, f"<style>{ruled}</style>{''.join(kinds[:50])}") == []
        found = "line 1: the style rules are tested more than 1000000 times"
        assert refusal(tmp_path, f"<style>{ruled}</style>{''.join(kinds)}") == found

    def test_elements_of_one_kind_are_tested_once(self, tmp_path: Path) -> None:
        """Five thousand squares under two thousand rules have their colour: it is found for the first."""
        ruled = "*{fill:red}" * 2_000 + ".leaf{fill:lime}"
        body = '<path class="leaf {}" id="p{}" d="M 0 0 h 9 v 9 z"/>'
        shapes = read_body(
            tmp_path, f"<style>{ruled}</style>{''.join(body.format(n, n) for n in range(5000))}"
        )
        assert [shape.fill for shape in shapes[::999]] == ["#00ff00"] * 6


def test_a_drawing_as_large_as_they_come_is_read(tmp_path: Path) -> None:
    """Twenty groups deep, with thousands of rules for a class each and ten thousand dashed lines."""
    rules = "".join(f".cls-{n}{{stroke:#{n:06x};stroke-width:.5}}" for n in range(3000))
    lines = "".join(
        f'<path class="cls-{n % 3000}" stroke-dasharray="3 2" d="M{n % 90} 5l9 80l1 -70"/>'
        for n in range(10_000)
    )
    path = tmp_path / "large.svg"
    path.write_text(drawing(f"<style>{rules}</style>{nested('<g id="a">', 20, lines)}"))
    assert len(read_svg(path, w=2000, h=2000)) == 10_000
