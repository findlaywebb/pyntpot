"""A drawing painted by a recipe: where its parts go, and what the drawing itself says of them."""

import dataclasses
from collections.abc import Sequence

import numpy as np
import pytest

from pyntpot.ink import (
    Colour,
    Gradient,
    Handling,
    Looseness,
    Recipe,
    Shape,
    Sheet,
    Variation,
    paint_by_recipe,
    placed,
)
from pyntpot.ink.recipe_geometry import moved_by_recipe, things_by_entry
from pyntpot.ink.shapes import line_arrays

from support.recipes import GREEN, RED, H, Parts, W, box, flat_fill, laid, levels, line, only


@pytest.fixture(scope="module")
def sheet() -> Sheet:
    """One piece of paper for every layer looked at here."""
    return Sheet(w=W, h=H, gran_px=4.0, seed=3)


class TestAsTheDrawingHasIt:
    """What the drawing says of its own fills and strokes, where the recipe does not."""

    RUN = Gradient(
        stops=((0.0, Colour("#1d4e89"), 1.0), (1.0, Colour("#ffffff"), 1.0)),
        to_unit=(1 / 70, 0, 0, 1 / 70, -40 / 70, 0),
    )
    GRADED = dataclasses.replace(box(40, 30, 110, 80, fill=RED), gradient=RUN)

    def test_a_gradient_is_a_wash_that_fades(self, sheet: Sheet) -> None:
        """Blue to white is one wash of blue, strong on the left; a named pigment is laid flat."""
        faded = only(laid([self.GRADED], {}, sheet))
        assert faded[45:65, 44:54].mean() > 3 * faded[45:65, 96:106].mean() > 0
        named = Handling(pigment="indigo", fill=flat_fill)
        flat = laid([self.GRADED], {"*": named}, sheet)[levels("indigo")]
        assert flat[45:65, 44:54].mean() == pytest.approx(flat[45:65, 96:106].mean())

    def test_a_translucent_fill_is_paler_and_shows_what_is_behind(self, sheet: Sheet) -> None:
        """At half its opacity it is half as strong, and the far box is whole under it."""
        far = box(40, 30, 110, 80, fill=GREEN)
        near = box(75, 20, 130, 90, fill=RED)
        glaze = dataclasses.replace(near, fill_opacity=0.5)
        solid, both = (laid([far, one], {}, sheet) for one in (near, glaze))
        red = next(iter(solid))
        assert both[red][40:70, 90:120].mean() == pytest.approx(
            solid[red][40:70, 90:120].mean() / 2, rel=0.05
        )
        assert both[levels("sap_green")][40:70, 85:105].min() > 0.3

    def test_a_translucent_fill_is_paler_at_both_ends_of_a_grade(self, sheet: Sheet) -> None:
        """Half opaque is half as strong, wherever across the part."""
        whole = box(30, 20, 120, 90, fill=GREEN)
        how: Parts = {"*": Handling(pigment="indigo", body=(0.4, 0.8), toward_deg=0.0, pool=0.0)}
        full, half = (
            only(laid([dataclasses.replace(whole, fill_opacity=k)], how, sheet)) for k in (1.0, 0.5)
        )
        for part in (slice(35, 50), slice(100, 115)):
            ratio = half[30:80, part].mean() / full[30:80, part].mean()
            assert ratio == pytest.approx(0.5, abs=0.01)

    def test_a_part_off_the_plate_stops_no_other(self, sheet: Sheet) -> None:
        """What lies behind it is painted all the same."""
        away = box(300, 20, 340, 60, fill=GREEN)
        seen = box(30, 20, 120, 90, fill=GREEN)
        assert only(laid([seen, away], {}, sheet)).max() > 0.2

    def test_a_dashed_stroke_is_dashed_and_a_pale_one_pale(self, sheet: Sheet) -> None:
        """Four dashes of a line at half its opacity, and the caller's own stroke is given them."""
        drawn = dataclasses.replace(line(50), dashes=(20.0, 15.0), stroke_opacity=0.5)
        ink = only(laid([drawn], {}, sheet))
        assert 0.3 < ink.max() <= 0.5
        assert np.count_nonzero(np.diff((ink.max(axis=0) > 0.2).astype(int)) == 1) == 4
        counted = []

        def count(lines: Sequence[np.ndarray], width: float, under: Sheet, seed: int) -> np.ndarray:
            counted.append((len(lines), width, seed > 0))
            return np.ones((under.h, under.w), np.float32)

        density = only(laid([drawn], {"*": Handling(stroke=count, ink="indigo")}, sheet))
        assert counted == [(4, 2.0, True)]
        assert (density == 0.5).all()


class TestGeometry:
    """What a recipe does to the drawing before it is painted."""

    BLADE = Shape.from_points(
        [[[0, 0], [20, -6], [40, 0], [20, 6]]], closed=True, fill=GREEN, classes=("blade",)
    )
    RIB = Shape.from_points([[[0, 0], [38, 0]]], stroke=RED, stroke_width=1.0)

    def test_leaves_vary_as_leaves(self, sheet: Sheet) -> None:
        """Six leaves placed as things come out six ways, and every rib is on its own blade."""
        places = [(5.0 + 48 * (i % 3), 25.0 + 50 * (i // 3)) for i in range(6)]
        leaves = [
            shape for at in places for shape in placed([self.BLADE, self.RIB], to=at, group="leaf")
        ]
        vary = Handling(vary=Variation(turn_deg=16.0, bend_deg=20.0, scale=0.05))
        plain = Handling(ink="indigo", width=0.5, fill=flat_fill, body=1.0)
        shown = laid(leaves, {".leaf": vary, "*": plain}, sheet, seed=2)
        blades, ribs = shown[levels("sap_green")], shown[levels("indigo")]
        assert blades[ribs > 0.5].mean() > 0.8
        cuts = {
            blades[int(y) - 20 : int(y) + 20, int(x) : int(x) + 40].tobytes() for x, y in places
        }
        assert len(cuts) == 6

    def test_a_last_word_on_varying_is_the_one_that_counts(self, sheet: Sheet) -> None:
        """An entry that says not to vary undoes the one before it."""
        said: Parts = {
            "*": Handling(vary=Variation(turn_deg=30.0)),
            ".blade": Handling(vary=Variation()),
        }
        leaf = placed([self.BLADE], to=(50, 50))
        assert np.array_equal(only(laid(leaf, said, sheet)), only(laid(leaf, {}, sheet)))

    @pytest.mark.parametrize("scale", [1.0, 0.5, 0.2])
    def test_a_test_of_a_shape_is_asked_once_at_full_size(self, scale: float) -> None:
        """At any scale a function sees each shape as the print has it, before it is warped, and only once."""
        shapes = [box(30, 20, 90, 80, fill=GREEN), line(95)]
        asked: list[tuple[float, float]] = []

        def wide(shape: Shape) -> bool:
            """Whether it is over 70 pixels across."""
            across, down = np.ptp(line_arrays(shape)[0], axis=0).tolist()
            asked.append((round(across, 6), round(down, 6)))
            return bool(across > 70)

        said: Parts = {wide: Handling(vary=Variation(shift_px=3.0), ink="indigo", width=2.0)}
        small = Sheet(w=round(W * scale), h=round(H * scale), gran_px=4.0, seed=3, scale=scale)
        layers = laid([_times(one, scale) for one in shapes], said, small, warp_px=8.0)
        assert asked == [(60.0, 60.0), (120.0, 0.0)]
        assert set(layers) == {levels("sap_green"), levels("indigo")}

    def test_looseness_goes_to_the_part_it_is_said_of(self, sheet: Sheet) -> None:
        """A loose line leaves the colour alone, and loose colour the line."""
        shape = box(40, 30, 110, 80, fill=GREEN, stroke=RED, stroke_width=2.0)
        plain = list(laid([shape], {}, sheet).values())
        loose = Looseness(sway_px=3.0)
        by_line = list(laid([shape], {"*": Handling(loose_line=loose)}, sheet).values())
        by_colour = list(laid([shape], {"*": Handling(loose_colour=loose)}, sheet).values())
        assert [np.array_equal(a, b) for a, b in zip(plain, by_line, strict=True)] == [True, False]
        assert [np.array_equal(a, b) for a, b in zip(plain, by_colour, strict=True)] == [
            False,
            True,
        ]

    def test_shared_edges_leave_no_paper_between_cells(self, sheet: Sheet) -> None:
        """Two fields with a hedge in common still meet all along it when they are redrawn."""
        fields = [box(20, 20, 75, 90, fill=GREEN), box(75, 20, 130, 90, fill=GREEN)]
        bend: Parts = {
            "*": Handling(
                pigment="sap_green",
                loose_colour=Looseness(sway_px=5.0, sway_cell_px=30.0),
                fill=flat_fill,
            )
        }
        shared = only(laid(fields, bend, sheet, share_edges=True))
        apart = only(laid(fields, bend, sheet))
        inside = (slice(35, 75), slice(50, 100))
        assert shared[inside].min() > 0.4
        assert apart[inside].min() < 0.1

    def test_another_seed_warps_and_varies_it_another_way(self) -> None:
        """Both are drawn from the drawing's seed, and a seed gives the same one again."""
        bent, varied = (
            Recipe(warp_px=6.0),
            Recipe(parts={"*": Handling(vary=Variation(shift_px=6))}),
        )
        for recipe in (bent, varied):
            things = things_by_entry([line(50)], recipe)
            first, again, other = (
                line_arrays(moved_by_recipe([line(50)], recipe, things, seed=seed)[0])[0]
                for seed in (1, 1, 2)
            )
            np.testing.assert_array_equal(first, again)
            assert abs(first[0] - other[0]).max() > 0.5

    def test_a_proof_is_the_same_drawing(self) -> None:
        """At half the scale every stroke and edge is where the print has it."""
        shapes = [box(40, 30, 110, 80, fill=GREEN, stroke=RED, stroke_width=4.0), line(95)]
        loose = Looseness(sway_px=4.0, sway_cell_px=40.0, pull_px=60.0)
        colour = Looseness(sway_px=4.0, sway_cell_px=40.0)
        recipe = Recipe(parts={"*": Handling(loose_line=loose, loose_colour=colour)}, warp_px=5.0)
        full = paint_by_recipe([_times(one, 2.0) for one in shapes], recipe, w=300, h=220, seed=4)
        proof = paint_by_recipe(shapes, recipe, w=150, h=110, seed=4, scale=0.5)
        small = full.reshape(110, 2, 150, 2, 3).mean(axis=(1, 3))
        assert np.abs(small - proof).mean() < 0.03
        other = paint_by_recipe(shapes, recipe, w=150, h=110, seed=5, scale=0.5)
        assert np.abs(small - other).mean() > 0.04


def _times(shape: Shape, k: float) -> Shape:
    """A shape `k` times the size."""
    return placed([shape], scale=k)[0]
