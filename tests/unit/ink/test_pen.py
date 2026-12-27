"""A pen's settings: what each kind is, and what is refused."""

import math
from dataclasses import replace

import pytest

from pyntpot.ink.pen import Pen


class TestKinds:
    """The four usual pens."""

    def test_only_a_pencil_and_a_crayon_are_dry(self) -> None:
        """Ink floods the tooth, and graphite and wax catch on it."""
        dry = [kind(2.0).dry for kind in (Pen.pointed, Pen.ruling, Pen.pencil, Pen.crayon)]
        assert dry == [False, False, True, True]

    def test_a_ruling_pen_is_steadier_than_a_pointed_one(self) -> None:
        """It neither swells with the pull nor lifts to a point."""
        ruling, pointed = Pen.ruling(2.0), Pen.pointed(2.0)
        assert ruling.swell == 0 < pointed.swell
        assert ruling.lift_to > pointed.lift_to
        assert ruling.vary < pointed.vary

    @pytest.mark.parametrize(("width", "taper"), [(0.8, 8.4), (3.0, 21.0)], ids=["fine", "broad"])
    def test_a_pointed_pens_taper_follows_its_width(self, width: float, taper: float) -> None:
        """A broad line takes longer to lift, and a fine one no less than 8.4 pixels."""
        assert Pen.pointed(width).lift_px == pytest.approx(taper)


class TestRefusals:
    """A pen that says nothing sensible is refused when it is made."""

    @pytest.mark.parametrize(
        ("field", "value"),
        [
            ("width_px", 0.0),
            ("width_px", -1.0),
            ("width_px", math.nan),
            ("lift_px", -1.0),
            ("dip_px", math.inf),
            ("swell", 1.2),
            ("vary", 1.2),
            ("lift_to", 1.2),
            ("speed", 1.2),
            ("ink", 1.2),
            ("drain", 1.2),
            ("skip", 1.2),
            ("skip", -0.1),
        ],
    )
    def test_a_field_out_of_its_range_names_itself(self, field: str, value: float) -> None:
        """The message says which field is wrong."""
        with pytest.raises(ValueError, match=field):
            replace(Pen(width_px=1.0), **{field: value})

    def test_a_pull_may_be_any_way(self) -> None:
        """A left-handed pen is pulled the other way, at an angle under 0."""
        assert Pen(width_px=1.0, pull_deg=-60.0).pull_deg == -60.0
