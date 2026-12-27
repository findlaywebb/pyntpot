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

    @pytest.mark.parametrize(
        ("pen", "is_"),
        [
            (
                Pen.pointed(2.0),
                Pen(
                    width_px=2.0, swell=0.45, vary=0.14, blob=0.35, lift_px=14.0, lift_to=0.25, speed=0.18,
                    ink=0.92, dip_px=1500.0, drain=0.25, skip=0.25, ragged_px=0.35,
                ),
            ),
            (
                Pen.ruling(2.0),
                Pen(
                    width_px=2.0, vary=0.09, blob=0.45, lift_px=4.0, lift_to=0.7, speed=0.06,
                    ink=0.92, dip_px=1500.0, drain=0.25, skip=0.3, ragged_px=0.35,
                ),
            ),
            (
                Pen.pencil(2.0),
                Pen(
                    width_px=2.0, swell=0.1, vary=0.18, blob=0.05, lift_px=20.0, lift_to=0.5, speed=0.1,
                    ink=0.62, dry=True,
                ),
            ),
            (
                Pen.crayon(2.0),
                Pen(
                    width_px=2.0, vary=0.12, blob=0.05, lift_px=10.0, lift_to=0.6, speed=0.05, ink=0.85,
                    dry=True,
                ),
            ),
        ],
        ids=["pointed", "ruling", "pencil", "crayon"],
    )  # fmt: skip
    def test_a_kind_is_what_pictures_were_drawn_with(self, pen: Pen, is_: Pen) -> None:
        """Every setting is pinned: a change to one redraws every line in every picture that uses the kind."""
        assert pen == is_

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
