"""The grammars inside SVG attributes: what each reads, and that nothing else passes."""

import pytest

from pyntpot.ink.svg_grammar import length, numbers, path_data, transform


class TestNumbers:
    """A list of numbers, parted by white space, a comma or nothing."""

    @pytest.mark.parametrize(
        ("text", "expected"),
        [
            ("", []),
            (" \t\r\n\f", []),
            ("1 2,3 , 4", [1, 2, 3, 4]),
            ("1-2+3", [1, -2, 3]),
            ("0.5.25", [0.5, 0.25]),
            ("6.", [6]),
            ("007", [7]),
            ("1e2 1E-2 .5e+1", [100, 0.01, 5]),
        ],
        ids=["empty", "blank", "commas", "signs", "points", "trailing point", "zeros", "exponents"],
    )
    def test_reads(self, text, expected):
        """Each form SVG allows reads as its value."""
        assert numbers(text) == expected

    @pytest.mark.parametrize(
        ("text", "found"),
        [
            ("1 x 2", "'x 2' is not a number"),
            ("1,,2", "',2' is not a number"),
            (",1", "',1' is not a number"),
            ("1 2,", "'1 2,' ends in a comma"),
            ("1,", "'1,' ends in a comma"),
            ("\u00a01", "'\\xa01' is not a number"),
            ("1 2 , ", "'1 2 ,' ends in a comma"),
            ("1 nan", "'nan' is not a number"),
            ("\u0661", "'\u0661' is not a number"),
            ("1e999", "'1e999' is too large a number"),
        ],
        ids=[
            "letter",
            "two commas",
            "leading",
            "trailing",
            "one trailing",
            "no-break space",
            "spaced",
            "nan",
            "digit",
            "overflow",
        ],
    )
    def test_refuses(self, text, found):
        """Anything else is an error that quotes what was found."""
        with pytest.raises(ValueError) as caught:
            numbers(text)
        assert str(caught.value) == found

    def test_a_long_bad_value_is_quoted_in_part(self):
        """An error quotes 24 characters of a long value, not all of it."""
        with pytest.raises(ValueError) as caught:
            numbers("x" * 1000)
        assert str(caught.value) == f"{'x' * 24!r} is not a number"


class TestLength:
    """One length in the drawing's own units."""

    @pytest.mark.parametrize("text", ["12.5", " 12.5 ", "12.5px"], ids=["bare", "spaced", "px"])
    def test_reads(self, text):
        """A plain number and one in px are the same length."""
        assert length(text) == 12.5

    @pytest.mark.parametrize("text", ["5mm", "50%", "", "1 2", "px", "2em", "\u00a05"])
    def test_refuses(self, text):
        """Any other unit, or no number, is an error."""
        with pytest.raises(ValueError) as caught:
            length(text)
        assert str(caught.value) == f"{text!r} is not a length in plain numbers or px"


class TestTransform:
    """A `transform` attribute as one affine."""

    @pytest.mark.parametrize(
        ("text", "point"),
        [
            ("", (3, 2)),
            (" none ", (3, 2)),
            ("matrix(1 2 3 4 5 6)", (14, 20)),
            ("translate(10)", (13, 2)),
            ("translate(10, 20)", (13, 22)),
            ("scale(2)", (6, 4)),
            ("scale(2 3)", (6, 6)),
            ("rotate(90)", (-2, 3)),
            ("rotate(90 1 1)", (0, 3)),
            ("skewX(45)", (5, 2)),
            ("skewY(45)", (3, 5)),
            ("translate(10) scale(2)", (16, 4)),
            ("scale(2),translate (10)", (26, 4)),
        ],
    )
    def test_moves_a_point(self, text, point):
        """The point (3, 2) lands where SVG puts it, the last function applied first."""
        assert transform(text).transformPoint((3, 2)) == pytest.approx(point)

    @pytest.mark.parametrize(
        ("text", "found"),
        [
            ("spin(3)", "'spin(3)' is not a transform"),
            ("\u00a0scale(2)", "'\\xa0scale(2)' is not a transform"),
            ("scale(2) wobble", "'wobble' is not a transform"),
            ("scale 2", "'scale 2' is not a transform"),
            ("rotate(1 2)", "transform rotate does not take 2 numbers"),
            ("matrix(1 0 0 1)", "transform matrix does not take 4 numbers"),
            ("scale()", "transform scale does not take 0 numbers"),
            ("rotate(45deg)", "'deg' is not a number"),
        ],
    )
    def test_refuses(self, text, found):
        """An unknown function, a wrong count and a unit are errors that say which."""
        with pytest.raises(ValueError) as caught:
            transform(text)
        assert str(caught.value) == found


class TestPathData:
    """A path's `d`, checked and written out plainly."""

    @pytest.mark.parametrize(
        ("text", "plain"),
        [
            ("", ""),
            (" \n", ""),
            ("M1,2L3-4z", "M 1.0 2.0 L 3.0 -4.0 z"),
            ("m1 2 3 4H5v6", "m 1.0 2.0 3.0 4.0 H 5.0 v 6.0"),
            (
                "M0 0C1 2 3 4 5 6S1 2 3 4Q1 2 3 4T5 6",
                "M 0.0 0.0 C 1.0 2.0 3.0 4.0 5.0 6.0 S 1.0 2.0 3.0 4.0 Q 1.0 2.0 3.0 4.0 T 5.0 6.0",
            ),
            ("M0 0A5 6 7 0110 11", "M 0.0 0.0 A 5.0 6.0 7.0 0 1 10.0 11.0"),
            ("M0 0a5 6 7 0110 11", "M 0.0 0.0 a 5.0 6.0 7.0 0 1 10.0 11.0"),
            (
                "M0 0a5 5 0 1,0 1 1 5 5 0 0 1 2 2",
                "M 0.0 0.0 a 5.0 5.0 0.0 1 0 1.0 1.0 5.0 5.0 0.0 0 1 2.0 2.0",
            ),
        ],
        ids=[
            "empty",
            "blank",
            "compact",
            "implicit",
            "curves",
            "packed flags",
            "packed small",
            "two arcs",
        ],
    )
    def test_reads(self, text, plain):
        """Each command keeps its letter and its numbers, everything parted by one space."""
        assert path_data(text) == plain

    @pytest.mark.parametrize(
        ("text", "found"),
        [
            ("L 1 2", "path data begins with L, not with M"),
            ("12 M 0 0", "path data begins '12', not with M"),
            (" \u00a0M 0 0", "path data begins '\\xa0', not with M"),
            ("M 0 0 L 5 x 5", "path command L: 'x 5' is not a number"),
            ("M 0 0 L 5", "path command L takes 2 numbers, not 1"),
            ("M 0 0 L", "path command L takes 2 numbers, not 0"),
            ("M 0 0 C 1 2 3 4 5 6 7", "path command C takes 6 numbers, not 7"),
            ("M 0 0 Z 1", "path command Z takes 0 numbers, not 1"),
            ("M 0 0 A 5 5 0 2 0 1 1", "path command A: '2 0 1 1' is not a 0 or 1 flag"),
            ("M 0 0 A 5 5 0 1 0 1", "path command A takes 7 numbers, not 6"),
            ("M 0 0, L 1 1", "path command M: '0 0,' ends in a comma"),
        ],
    )
    def test_refuses(self, text, found):
        """Malformed data is an error that names the command and what was found."""
        with pytest.raises(ValueError) as caught:
            path_data(text)
        assert str(caught.value) == found
