"""A drawing painted by a recipe: what each thing it says does to the picture."""

import dataclasses
from collections.abc import Mapping, Sequence

import numpy as np
import pytest

from pyntpot.ink.brush import Brush, brush_from_id
from pyntpot.ink.colour import Colour
from pyntpot.ink.handling import Handling, Recipe
from pyntpot.ink.line_redrawing import Looseness
from pyntpot.ink.pen import Pen
from pyntpot.ink.pigment_registry import pigment
from pyntpot.ink.placing import placed
from pyntpot.ink.recipe_painting import drawing_layers, paint_by_recipe
from pyntpot.ink.selecting import Selector
from pyntpot.ink.shape_moving import Variation
from pyntpot.ink.shapes import Shape
from pyntpot.ink.sheet import Sheet

W, H = 150, 110
GREEN, RED = Colour("#4f7d36"), Colour("#a03020")
Parts = Mapping[Selector, Handling]


@pytest.fixture(scope="module")
def sheet() -> Sheet:
    """One piece of paper for every layer looked at here."""
    return Sheet(w=W, h=H, gran_px=4.0, seed=3)


def box(x0: float, y0: float, x1: float, y1: float, **look) -> Shape:
    """A rectangle."""
    return Shape.from_points([[[x0, y0], [x1, y0], [x1, y1], [x0, y1]]], closed=True, **look)


def line(y: float, wide: float = 2.0) -> Shape:
    """A level line most of the way across."""
    return Shape.from_points([[[15.0, y], [135.0, y]]], stroke=RED, stroke_width=wide)


def laid(
    shapes: Sequence[Shape], parts: Parts, sheet: Sheet, seed: int = 0, **recipe
) -> dict[tuple[int, int, int], np.ndarray]:
    """Each density a recipe lays, by its pigment's colour in whole levels."""
    layers = drawing_layers(shapes, Recipe(parts=parts, **recipe), sheet, seed=seed)
    out = {}
    for layer in layers:
        assert layer[0] is not None
        out[_whole(layer[1])] = layer[0]
    return out


def only(densities: dict[tuple[int, int, int], np.ndarray]) -> np.ndarray:
    """The one density there is."""
    (density,) = densities.values()
    return density


def levels(name: str) -> tuple[int, int, int]:
    """A pigment's colour in whole levels."""
    return _whole(pigment(name).colour.rgb)


class TestFills:
    """How a fill is laid."""

    BOX = box(40, 30, 110, 80, fill=GREEN, classes=("field",))

    def test_a_pigment_is_the_nearest_until_it_is_named(self, sheet: Sheet) -> None:
        """A green box is sap green by itself, indigo when told, and two pigments when mixed."""
        assert list(laid([self.BOX], {}, sheet)) == [levels("sap_green")]
        assert list(laid([self.BOX], {".field": Handling(pigment="indigo")}, sheet)) == [
            levels("indigo")
        ]
        mixed = laid(
            [self.BOX], {"*": Handling(pigment={"indigo": 0.25, "raw_sienna": 0.75})}, sheet
        )
        weak, strong = mixed[levels("indigo")], mixed[levels("raw_sienna")]
        assert weak[45:65, 60:90].mean() == pytest.approx(strong[45:65, 60:90].mean() / 3, rel=0.02)

    def test_a_grade_runs_the_way_it_is_pointed(self, sheet: Sheet) -> None:
        """From 0.8 to 0.1 it starts strong on the left at 0 degrees, and at the top at 90."""
        across = only(laid([self.BOX], {"*": Handling(body=(0.8, 0.1), toward_deg=0.0)}, sheet))
        down = only(laid([self.BOX], {"*": Handling(body=(0.8, 0.1), toward_deg=90.0)}, sheet))
        assert across[45:65, 45:55].mean() > 2.5 * across[45:65, 95:105].mean() > 0
        assert down[35:42, 60:90].mean() > 2.5 * down[68:75, 60:90].mean() > 0
        assert across[35:45, 60:90].mean() == pytest.approx(across[65:75, 60:90].mean(), rel=0.2)

    def test_a_pool_is_a_share_of_the_strength_beside_it(self, sheet: Sheet) -> None:
        """A wash that fades out takes its dark edge with it, and with no pool there is none."""
        fades = Handling(body=(0.6, 0.0), toward_deg=0.0)
        pooled = only(laid([self.BOX], {"*": dataclasses.replace(fades, pool=1.0)}, sheet))
        plain = only(laid([self.BOX], {"*": dataclasses.replace(fades, pool=0.0)}, sheet))
        gained = pooled - plain
        assert gained[40:70, 41:46].mean() > 0.1
        assert gained[40:70, 104:109].mean() < 0.02

    def test_hatching_is_strokes_that_follow_the_lines_it_is_shown(self, sheet: Sheet) -> None:
        """Bare paper shows between the strokes, and they run down where the drawing's lines do."""
        guide = Shape.from_points([[[75.0, 20.0], [75.0, 90.0]]], classes=("rib",))
        hatched = Handling(fill="hatch", toward_deg=0.0, spacing_px=(5.0, 9.0), length_px=30.0)
        level = only(laid([self.BOX, guide], {"*": hatched}, sheet))
        followed: Parts = {"*": dataclasses.replace(hatched, follow=".rib")}
        steep = only(laid([self.BOX, guide], followed, sheet))
        for strokes, along in ((level, 1), (steep, 0)):
            inside = strokes[34:76, 44:106]
            assert (inside < 0.1).mean() > 0.2
            assert (inside > 0.5).mean() > 0.05
            rough = [np.abs(np.diff(inside, axis=axis)).mean() for axis in (0, 1)]
            assert rough[1 - along] > 2 * rough[along]

    @pytest.mark.parametrize("fill", ["crayon", "stipple", "ruled", "mezzotint"])
    def test_a_tint_is_as_dark_as_it_is_told_and_keeps_to_its_part(
        self, fill: str, sheet: Sheet
    ) -> None:
        """Twice the strength is a good deal more ink, broken by paper, and none of it is outside."""
        pale, dark = (
            only(laid([self.BOX], {"*": Handling(fill=fill, body=body)}, sheet))
            for body in (0.3, 0.6)
        )
        assert dark.sum() > 1.5 * pale.sum() > 0
        assert pale[34:76, 44:106].std() > 0.08
        assert dark[:, :36].max() == dark[:25].max() == 0.0

    def test_rules_stand_as_far_apart_and_run_the_way_they_are_told(self, sheet: Sheet) -> None:
        """Level rules at 10 px are level, and five of them cross a box 50 px high."""
        said = Handling(fill="ruled", body=0.5, angle_deg=0.0, spacing_px=(10.0, 10.0))
        ink = only(laid([self.BOX], {"*": said}, sheet))[:, 60:90].mean(axis=1) > 0.2
        assert np.count_nonzero(np.diff(ink.astype(int)) == 1) == 5
        steep = only(
            laid(
                [self.BOX], {"*": dataclasses.replace(said, angle_deg=np.full((H, W), 90.0))}, sheet
            )
        )
        assert np.count_nonzero(np.diff((steep[45:65].mean(axis=0) > 0.2).astype(int)) == 1) == 7

    def test_hatching_runs_by_an_array_of_angles(self, sheet: Sheet) -> None:
        """A field that is level on the left and upright on the right is followed on both sides."""
        angles = np.zeros((H, W))
        angles[:, 75:] = 90.0
        said = Handling(fill="hatch", angle_deg=angles, spacing_px=(5.0, 9.0), length_px=24.0)
        strokes = only(laid([self.BOX], {"*": said}, sheet))
        for part, along in ((strokes[34:76, 44:72], 1), (strokes[34:76, 80:106], 0)):
            rough = [np.abs(np.diff(part, axis=axis)).mean() for axis in (0, 1)]
            assert rough[1 - along] > 1.5 * rough[along]

    def test_a_fill_may_be_the_callers_own(self, sheet: Sheet) -> None:
        """It is handed a window of the plate with its cover and strength, and is laid where it is."""
        seen = []

        def flat(cover: np.ndarray, body: np.ndarray, under: Sheet, seed: int) -> np.ndarray:
            seen.append((cover.shape, body.shape, (under.h, under.w), seed))
            return cover * body

        density = only(laid([self.BOX], {"*": Handling(fill=flat, body=0.5)}, sheet))
        (cover, body, under, _), *more = seen
        assert not more
        assert cover == body == under == (110, 150)
        assert np.allclose(density, 0.5 * self.BOX.mask(w=W, h=H))

    def test_a_near_fill_hides_a_far_one_and_leaves_a_gap_if_asked(self, sheet: Sheet) -> None:
        """Paper as wide as the gap is left between two that overlap, and none of the far within."""
        near = box(75, 20, 130, 90, fill=RED, classes=("near",))
        for gap, bare in ((0.0, 0), (8.0, 7)):
            said: Parts = {"*": Handling(gap_px=gap, pool=0.0), ".near": Handling(gap_px=0.0)}
            far = laid([self.BOX, near], said, sheet)[levels("sap_green")]
            assert far[40:70, 82:].max() < 0.02
            assert far[40:70, 45:60].min() > 0.3
            row = far[45:65].mean(axis=0)
            assert abs((row[55:75] < 0.2).sum() - bare) <= 2

    def test_no_fill_shows_what_is_behind_and_no_body_hides_it(self, sheet: Sheet) -> None:
        """`none` is a pane of glass; a body of 0 is a piece of paper."""
        near = box(75, 20, 130, 90, fill=RED, classes=("near",))
        glass = only(laid([self.BOX, near], {".near": Handling(fill="none")}, sheet))
        paper = only(laid([self.BOX, near], {".near": Handling(body=0.0)}, sheet))
        assert glass[40:70, 85:105].min() > 0.3
        assert paper[40:70, 85:105].max() < 0.02

    def test_a_shape_made_from_data_is_filled_once_a_pigment_is_named(self, sheet: Sheet) -> None:
        """With no colours of its own it is nothing until then."""
        bare = box(40, 30, 110, 80)
        assert laid([bare], {}, sheet) == {}
        assert list(laid([bare], {"*": Handling(pigment="indigo")}, sheet)) == [levels("indigo")]

    def test_a_part_left_out_hides_nothing_and_is_not_there(self, sheet: Sheet) -> None:
        """Without the near box the far one is whole, bit for bit as if the near were deleted."""
        near = box(75, 20, 130, 90, fill=RED, stroke=RED, stroke_width=2.0, classes=("near",))
        without = laid([self.BOX, near], {".near": Handling(leave_out=True)}, sheet)
        assert np.array_equal(only(without), only(laid([self.BOX], {}, sheet)))


class TestStrokes:
    """How a stroke is laid."""

    def test_width_and_ink_and_brush(self, sheet: Sheet) -> None:
        """A stroke at four times its width has more ink, in the pigment named, and a brush has its own."""
        thin, wide = (
            laid([line(50)], {"*": Handling(ink="indigo", width=width)}, sheet)[levels("indigo")]
            for width in (1.0, 4.0)
        )
        assert wide.sum() > 1.4 * thin.sum() > 0

    @pytest.mark.parametrize(
        "own",
        [brush_from_id("MAJ6-e", 4.0)[0], Pen.ruling(4.0)],
        ids=["brush", "pen"],
    )
    def test_a_brush_or_a_pen_has_a_width_of_its_own(self, own: Brush | Pen, sheet: Sheet) -> None:
        """The stroke's width says nothing to it, and the recipe's `width` makes it wider."""
        narrow, broad, twice = (
            only(laid([line(50, wide=wide)], {"*": Handling(brush=own, width=k)}, sheet))
            for wide, k in ((1.0, 1.0), (9.0, 1.0), (1.0, 2.0))
        )
        assert np.array_equal(narrow, broad)
        assert twice.sum() > 1.3 * narrow.sum() > 0

    @pytest.mark.parametrize("name", ["pointed", "ruling", "pencil", "crayon", "MAJ6-e"])
    def test_a_point_by_name_is_as_wide_as_the_stroke(self, name: str, sheet: Sheet) -> None:
        """A stroke of 8 px is about 8 px deep with any of them, and one of 3 px about 3."""
        for wide in (3.0, 8.0):
            ink = only(laid([line(50, wide=wide)], {"*": Handling(brush=name)}, sheet))
            deep = (ink[:, 50:100] > ink.max() / 2).sum(axis=0).mean()
            assert 0.5 * wide < deep < 1.6 * wide

    def test_an_outline_is_drawn_round_a_part_that_has_none(self, sheet: Sheet) -> None:
        """A filled box gets a line round it, and a line that is there already stays as wide."""
        shape = box(40, 30, 110, 80, fill=GREEN)
        said: Parts = {"*": Handling(outline_px=3.0, ink="indigo", fill="none")}
        edge = laid([shape], said, sheet)[levels("indigo")]
        assert edge[28:33, 60:90].max(axis=0).min() > 0.2
        assert edge[45:65, 60:90].max() == 0.0
        ruled = laid([line(50)], {"*": Handling(outline_px=30.0)}, sheet)
        assert np.array_equal(only(ruled), only(laid([line(50)], {}, sheet)))

    def test_a_stroke_may_be_the_callers_own_or_nothing(self, sheet: Sheet) -> None:
        """It is handed the lines, how wide they are and the whole sheet; `none` lays nothing."""
        seen = []

        def flat(lines: Sequence[np.ndarray], width: float, under: Sheet, seed: int) -> np.ndarray:
            seen.append(([len(one) for one in lines], width, (under.h, under.w), type(seed)))
            return np.full((under.h, under.w), 0.25, np.float32)

        density = only(laid([line(50)], {"*": Handling(stroke=flat, width=1.5)}, sheet))
        assert seen == [([2], 3.0, (H, W), int)]
        assert (density == 0.25).all()
        assert laid([line(50)], {"*": Handling(stroke="none")}, sheet) == {}

    def test_strokes_lie_over_fills(self, sheet: Sheet) -> None:
        """A line far behind a wash is still laid after it."""
        layers = laid([line(50), box(40, 30, 110, 80, fill=GREEN)], {}, sheet)
        assert next(iter(layers)) == levels("sap_green")
        assert len(layers) == 2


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
        plain = Handling(ink="indigo", width=0.5, fill=_flat, body=1.0)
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
            "*": Handling(loose_colour=Looseness(sway_px=5.0, sway_cell_px=30.0), fill=_flat)
        }
        shared = only(laid(fields, bend, sheet, share_edges=True))
        apart = only(laid(fields, bend, sheet))
        inside = (slice(35, 75), slice(50, 100))
        assert shared[inside].min() > 0.4
        assert apart[inside].min() < 0.1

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


class TestPicture:
    """The whole picture."""

    SHAPES = (
        box(20, 20, 90, 70, fill=GREEN, stroke=RED, stroke_width=1.5),
        box(60, 40, 130, 95, fill=RED, classes=("near",)),
        line(100),
    )

    def test_a_seed_is_a_picture(self) -> None:
        """The same call paints the same bytes, and another seed others."""
        recipe = Recipe(parts={"*": Handling(loose_line=Looseness(sway_px=1.0))})
        one, two, other = (
            paint_by_recipe(self.SHAPES, recipe, w=W, h=H, seed=seed) for seed in (1, 1, 2)
        )
        assert one.shape == (H, W, 3)
        assert np.array_equal(one, two)
        assert not np.array_equal(one, other)

    def test_taking_a_part_out_moves_no_other(self, sheet: Sheet) -> None:
        """Without a far-off line the boxes' layers have the same bits."""
        said: Parts = {
            "*": Handling(loose_colour=Looseness(sway_px=2.0), fill="hatch", spacing_px=(5, 9))
        }
        every, fewer = (laid(shapes, said, sheet) for shapes in (self.SHAPES, self.SHAPES[:2]))
        assert np.array_equal(every[levels("sap_green")], fewer[levels("sap_green")])

    def test_two_parts_of_one_size_are_not_hatched_alike(self, sheet: Sheet) -> None:
        """Two boxes the same shape in two places have strokes of their own."""
        pair = [box(10, 20, 50, 60, fill=GREEN), box(90, 20, 130, 60, fill=GREEN)]
        strokes = only(laid(pair, {"*": Handling(fill="hatch", spacing_px=(5, 9))}, sheet))
        assert not np.allclose(strokes[20:60, 10:50], strokes[20:60, 90:130], atol=0.2)


def _whole(rgb: np.ndarray | Sequence[float]) -> tuple[int, int, int]:
    """A colour in whole levels."""
    red, green, blue = (round(float(channel) * 255) for channel in rgb)
    return red, green, blue


def _flat(cover: np.ndarray, body: np.ndarray, sheet: Sheet, seed: int) -> np.ndarray:
    """A fill with no edge of its own."""
    del sheet, seed
    return cover * body


def _times(shape: Shape, k: float) -> Shape:
    """A shape `k` times the size."""
    return placed([shape], scale=k)[0]
