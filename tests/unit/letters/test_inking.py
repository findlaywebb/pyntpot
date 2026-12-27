"""How letters are put on paper: what an inking refuses."""

from dataclasses import fields, replace

import pytest

from pyntpot.letters import CRAYONED, ENGRAVED, PENCILLED, PENNED, InkingStyle


class TestInkingStyle:
    """The numbers of an inking."""

    def test_the_default_is_the_engraver_s(self) -> None:
        """An inking of nothing said is `ENGRAVED`, and the four differ."""
        assert InkingStyle() == ENGRAVED
        assert len({ENGRAVED, PENNED, PENCILLED, CRAYONED}) == 4

    @pytest.mark.parametrize("name", [f.name for f in fields(InkingStyle) if f.name != "ink"])
    def test_a_number_under_nothing_is_refused(self, name: str) -> None:
        """Every number is 0 or more, finite, and the refusal names it."""
        for value in (-0.1, float("nan"), float("inf")):
            with pytest.raises(ValueError, match=name):
                replace(ENGRAVED, **{name: value})

    def test_a_share_over_one_is_refused(self) -> None:
        """A share is one at most, and a length may be more."""
        with pytest.raises(ValueError, match="fade is from 0 to 1, got"):
            replace(PENNED, fade=1.2)
        assert replace(PENNED, spread_px=1.2, wander=1.5).wander == 1.5

    @pytest.mark.parametrize("name", ["dip_em", "soft_px"])
    def test_what_is_divided_by_is_over_nothing(self, name: str) -> None:
        """A dip that carries nothing and an edge with no blur are refused."""
        with pytest.raises(ValueError, match=name):
            replace(PENNED, **{name: 0.0})

    def test_the_ink_is_a_colour(self) -> None:
        """A plain string is taken as a colour, and one that is none is refused."""
        assert replace(PENNED, ink="#123456").ink == "#123456"
        with pytest.raises(ValueError, match="brown"):
            replace(PENNED, ink="brown")
