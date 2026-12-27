"""Copies in an SVG drawing: what `use` puts where, what it hands down, and where it stops."""

import math

import numpy as np
import pytest

from pyntpot.ink import select

from support.svg import drawing, read_body

LEAF = '<path id="leaf" class="leaf" d="M 0 0 h 10 v 10 z"/>'
XLINK = 'xmlns:xlink="http://www.w3.org/1999/xlink"'


def refusal(tmp_path, body):
    """The message a drawing is refused with, from its line on."""
    with pytest.raises(ValueError) as caught:
        read_body(tmp_path, body)
    return str(caught.value).removeprefix(f"{tmp_path / 'drawing.svg'}, ")


class TestCopies:
    """A `use` draws as if what it refers to were written where it stands."""

    @pytest.mark.parametrize(
        ("body", "written"),
        [
            (f'<defs>{LEAF}</defs><use href="#leaf" x="5" y="7"/>', "translate(5 7)"),
            (
                f'<use href="#leaf" x="5" transform="rotate(30)"/><defs>{LEAF}</defs>',
                "rotate(30) translate(5 0)",
            ),
            (
                (
                    f'<defs {XLINK}><g id="twig" transform="scale(2)">{LEAF}</g></defs>'
                    f'<g transform="translate(3 4)"><use {XLINK} xlink:href="#twig"/></g>'
                ),
                "translate(3 4) scale(2)",
            ),
            (
                (
                    f'<symbol id="s" viewBox="0 0 10 20">{LEAF}</symbol>'
                    '<use href="#s" x="10" width="40" height="40"/>'
                ),
                "translate(20 0) scale(2)",
            ),
            (f'<symbol id="s" viewBox="0 0 10 10">{LEAF}</symbol><use href="#s"/>', "scale(10)"),
            (f'<symbol id="s">{LEAF}</symbol><use href="#s" width="4" height="4"/>', ""),
        ],
        ids=["before", "after", "a group in a group", "a symbol", "a symbol by itself", "no box"],
    )
    def test_it_is_the_element_written_out(self, tmp_path, body, written):
        """Each copy has the points of the same leaf under one `transform`."""
        (copy,) = read_body(tmp_path, body)
        (leaf,) = read_body(tmp_path, f'<g transform="{written}">{LEAF}</g>')
        assert np.allclose(copy.lines, leaf.lines)

    def test_paint_comes_down_through_it(self, tmp_path):
        """What a leaf does not say is the `use`'s to say; what it says stands."""
        plain, own = read_body(
            tmp_path,
            '<defs><path id="a" d="M 0 0 h 9 v 9"/><path id="b" fill="red" d="M 0 0 h 9 v 9"/>'
            '</defs><g fill="blue"><use href="#a" fill="lime"/><use href="#b" fill="lime"/></g>',
        )
        assert (plain.fill, own.fill) == ("#00ff00", "#ff0000")

    def test_a_copy_of_a_copy(self, tmp_path):
        """A twig of two leaves, used twice, is four leaves in four places."""
        shapes = read_body(
            tmp_path,
            f'<defs>{LEAF}<g id="twig"><use href="#leaf"/><use href="#leaf" x="20"/></g></defs>'
            '<use href="#twig"/><use href="#twig" y="30"/>',
        )
        assert [shape.lines[0][0] for shape in shapes] == [(0, 0), (20, 0), (0, 30), (20, 30)]

    def test_nothing_to_copy_is_nothing(self, tmp_path):
        """A `use` with no `href`, a hidden one, and one of a symbol of no size draw nothing."""
        body = (
            f'<symbol id="s" viewBox="0 0 10 10">{LEAF}</symbol>'
            '<use/><use href="#s" display="none"/><use href="#s" width="0"/>'
        )
        assert read_body(tmp_path, body) == []


class TestGroups:
    """What stands round a shape is what it is part of."""

    def test_each_named_thing_round_a_shape_is_a_group(self, tmp_path):
        """From the outside in, by class or by id; one with neither says nothing."""
        (shape,) = read_body(
            tmp_path,
            f'<g id="tree"><g><g class="bough  old">{LEAF}</g></g></g>',
        )
        assert [(one.name, one.classes) for one in shape.groups] == [
            ("tree", ()),
            ("", ("bough", "old")),
        ]
        assert shape.classes == ("leaf",)

    def test_each_copy_is_a_thing_of_its_own(self, tmp_path):
        """Three copies of a leaf and its rib are picked as three things of two shapes."""
        body = (
            '<symbol id="s" class="leaf"><path d="M 0 0 h 9 v 9"/><path d="M 0 0 h 5"/></symbol>'
            '<use href="#s"/><use href="#s" x="20"/><use href="#s" x="40"/>'
        )
        things = select(read_body(tmp_path, body), ".leaf")
        assert [len(thing) for thing in things] == [2, 2, 2]
        assert [thing[0].lines[0][0][0] for thing in things] == [0, 20, 40]


class TestLimits:
    """A drawing cannot copy itself without end."""

    @pytest.mark.parametrize(
        ("body", "name"),
        [
            ('<g id="a"><use href="#a"/></g>', "a"),
            ('<g id="a"><use href="#b"/></g><g id="b"><use href="#a"/></g>', "b"),
            ('<symbol id="a"><use href="#a"/></symbol><use href="#a"/>', "a"),
        ],
        ids=["itself", "by way of another", "a symbol"],
    )
    def test_a_use_that_reaches_itself_is_refused(self, tmp_path, body, name):
        """The message names what comes round again."""
        assert refusal(tmp_path, body) == f"line 1: <use> of #{name} comes back to itself"

    def test_a_use_that_doubles_without_end_is_stopped(self, tmp_path):
        """Forty groups each of two of the one before would be a million million squares."""
        chain = "".join(
            f'<g id="g{n}"><use href="#g{n - 1}"/><use href="#g{n - 1}"/></g>' for n in range(1, 41)
        )
        body = f'<defs><rect id="g0" width="1" height="1"/>{chain}</defs><use href="#g40"/>'
        assert math.log10(2**40) > 12
        assert refusal(tmp_path, body) == "line 1: <use> makes more than 100000 copies"

    def test_a_large_drawing_with_no_copies_is_not_stopped(self, tmp_path):
        """The limit counts copies alone: a file may write as many elements as it likes."""
        body = "<g/>" * 100_001
        assert read_body(tmp_path, body) == []


def test_the_line_is_the_copied_elements_own(tmp_path):
    """What is wrong inside a symbol is reported where the symbol has it."""
    body = '\n<symbol id="s">\n<text/></symbol>\n<use href="#s"/>'
    assert drawing(body).count("\n") == 3
    assert refusal(tmp_path, body) == "line 3: <text> inside <use> is not supported"
