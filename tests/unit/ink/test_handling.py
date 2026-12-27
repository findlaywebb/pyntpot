"""What a recipe says of a shape, and what it is refused for."""

import dataclasses
import math
from typing import Any

import numpy as np
import pytest

from pyntpot.ink.colour import Colour
from pyntpot.ink.handling import Handling, Recipe, Settled
from pyntpot.ink.line_redrawing import Looseness
from pyntpot.ink.recipe_geometry import handled, things_by_entry
from pyntpot.ink.shapes import Group, Shape

NAN, INF = math.nan, math.inf
LEAF = Shape(
    lines=[[(0.0, 0.0), (9.0, 0.0), (0.0, 9.0)]],
    fill=Colour("#557744"),
    name="one",
    classes=("blade",),
    groups=(Group(classes=("leaf",)),),
)


def settled(shape: Shape, recipe: Recipe) -> Settled:
    """How a recipe paints a shape that is all there is of a drawing."""
    (said,) = handled(1, recipe, things_by_entry([shape], recipe))
    return said


class TestCascade:
    """How the entries of a recipe come together."""

    def test_a_later_entry_changes_what_it_names_and_leaves_the_rest(self) -> None:
        """By a star, a class, a group's class, an id and a test, each in its turn."""
        recipe = Recipe(
            parts={
                "*": Handling(body=0.2, pool=0.1, gap_px=1.0, damp=2.0, ink="indigo"),
                ".blade": Handling(body=0.4, pool=0.3),
                ".leaf": Handling(body=0.5, gap_px=3.0),
                lambda shape: len(shape.lines) == 1: Handling(damp=0.0),
                "#two": Handling(body=1.0),
            }
        )
        said = settled(LEAF, recipe)
        assert (said.body, said.pool, said.gap_px, said.damp, said.ink) == (
            0.5,
            0.3,
            3.0,
            0.0,
            "indigo",
        )

    def test_what_no_entry_says_is_the_plain_way(self) -> None:
        """An empty recipe leaves every field as `Settled` starts it."""
        plain, said = Settled(), settled(LEAF, Recipe())
        for field in dataclasses.fields(Settled):
            assert getattr(said, field.name) == getattr(plain, field.name)

    def test_the_two_records_have_the_same_fields(self) -> None:
        """What a `Handling` can say is what a shape is `Settled` as, in the same order."""
        names = [[one.name for one in dataclasses.fields(record)] for record in (Handling, Settled)]
        assert names[0] == names[1]


class TestRefusals:
    """What is caught when a recipe is made."""

    @pytest.mark.parametrize(
        ("said", "fault"),
        [
            (
                {"fill": "washh"},
                "or a function, got 'washh'; did you mean wash",
            ),
            ({"stroke": "pen"}, "stroke is 'ink', 'none' or a function, got 'pen'"),
            ({"pigment": "indgo"}, "indigo"),
            ({"pigment": {"indigo": 0.5, "ocre": 0.5}}, "ocre"),
            ({"pigment": {"indigo": (0.5, 1.2)}}, "indigo is a strength of 0 to 1, or a pair"),
            ({"ink": "#12"}, "#12"),
            ({"brush": "MAJ99-z"}, "MAJ99-z"),
            ({"follow": "vein"}, "'.vein'"),
            ({"body": 1.5}, "body is a strength of 0 to 1, or a pair of them, got 1.5"),
            ({"body": (0.1, 0.2, 0.3)}, "or a pair of them"),
            ({"gap_px": NAN}, "^gap_px is a finite length, got nan"),
            ({"line_gap_px": -INF}, "^line_gap_px is a finite length, got -inf"),
            ({"width": float("inf")}, "width is a number over 0"),
            ({"width": 0}, "width is a number over 0, got 0"),
            ({"open_width": 0.0}, "open_width is a number over 0, got 0.0"),
            ({"body_varies": 10.1}, "body_varies is a number of 0 to 10, got 10.1"),
            ({"toward_deg": NAN}, "toward_deg is a finite angle, got nan"),
            ({"angle_deg": -INF}, "angle_deg is a finite angle, got -inf"),
            ({"angle_deg": np.zeros(6)}, "angle_deg is one angle or .h, w. of them, got .6,."),
            ({"spacing_px": (9.0, 3.0)}, "spacing_px is .nearest, farthest."),
            ({"spacing_px": (3.0, INF)}, "spacing_px is .nearest, farthest."),
            ({"loose_colour": Looseness(pull_px=50.0)}, "a fill has one edge"),
        ],
        ids=lambda value: next(iter(value)) if isinstance(value, dict) else "",
    )
    def test_a_handling_that_cannot_be_painted_is_refused(
        self, said: dict[str, Any], fault: str
    ) -> None:
        """The message names the field and what it takes, or the name that is not known."""
        with pytest.raises(ValueError, match=fault):
            Handling(**said)

    @pytest.mark.parametrize(
        ("said", "fault"),
        [
            ({"warp_px": 90.0}, "warp_px is 0 to a fifteenth of warp_cell_px, here 20, got 90.0"),
            ({"warp_px": NAN}, "warp_px is 0 to a fifteenth of warp_cell_px, here 20, got nan"),
            ({"warp_cell_px": 0.0}, "warp_cell_px is a length over 0, got 0.0"),
        ],
        ids=["folds", "nan", "no-cell"],
    )
    def test_a_warp_that_cannot_be_made_is_refused(self, said: dict[str, Any], fault: str) -> None:
        """By the recipe's own names for it, when the recipe is made."""
        with pytest.raises(ValueError, match=fault):
            Recipe(**said)

    @pytest.mark.parametrize(
        "field", ["body_varies", "pool", "grain", "damp", "wait", "length_px", "outline_px"]
    )
    def test_a_share_or_a_length_starts_at_nothing(self, field: str) -> None:
        """Each may be 0, and none may be under it or be no number."""
        nothing: dict[str, Any] = {field: 0}
        assert getattr(Handling(**nothing), field) == 0
        for value in (-0.01, NAN, INF):
            said: dict[str, Any] = {field: value}
            with pytest.raises(ValueError, match=f"^{field} is a number of 0 or more, got"):
                Handling(**said)

    @pytest.mark.parametrize("fill", ["ruled", "crayon"])
    def test_a_field_of_angles_with_a_hole_is_refused_for_a_tint_that_runs_one_way(
        self, fill: str
    ) -> None:
        """By one entry when it is made, or by two when they come together on a shape."""
        holed = np.zeros((9, 9))
        holed[4, 4] = NAN
        fault = f"angle_deg is not finite everywhere, and a '{fill}' fill runs one way"
        with pytest.raises(ValueError, match=fault):
            Handling(fill=fill, angle_deg=holed)
        apart = Recipe(parts={"*": Handling(angle_deg=holed), ".blade": Handling(fill=fill)})
        with pytest.raises(ValueError, match=fault):
            settled(LEAF, apart)

    @pytest.mark.parametrize("fill", ["hatch", "stipple", "mezzotint", None])
    def test_a_hole_in_a_field_of_angles_is_kept_for_any_other_fill(self, fill: str | None) -> None:
        """Hatching leaves such a place bare, and the others take no notice of the angle."""
        holed = np.full((9, 9), NAN)
        said = settled(LEAF, Recipe(parts={"*": Handling(fill=fill, angle_deg=holed)}))
        assert said.angle_deg is holed

    def test_a_selector_that_is_not_one_is_refused(self) -> None:
        """A recipe for `leaf`, which is neither a class nor an id, says so when it is made."""
        with pytest.raises(ValueError, match=r"is it '\.leaf' or '#leaf'"):
            Recipe(parts={"leaf": Handling()})
