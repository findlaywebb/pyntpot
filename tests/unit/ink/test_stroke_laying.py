"""Strokes stopped at what lies in front of them, as a painter reserves a petal and draws the stem to it."""

import dataclasses

import numpy as np
import pytest

from pyntpot.ink import Handling, Looseness, Pen, Shape, Sheet, ink_lines

from support.recipes import GREEN, RED, H, Parts, W, box, laid, levels, line

STEM = line(55.0, 6.0)
PLAIN = Handling(ink="indigo", brush="ruling")
FINER_INSIDE = dataclasses.replace(PLAIN, open_width=0.5)


@pytest.fixture(scope="module")
def sheet() -> Sheet:
    """A small sheet of paper."""
    return Sheet(w=W, h=H, gran_px=4.0, seed=1)


def petal(**look) -> Shape:
    """A square that lies over the middle of the stem."""
    plain = box(50, 25, 100, 85, fill=GREEN, classes=("petal",))
    return dataclasses.replace(plain, **look)


def ink(shapes: list[Shape], parts: Parts, sheet: Sheet, **recipe) -> np.ndarray:
    """What is laid in the stem's colour."""
    named: Parts = {"*": PLAIN, **parts}
    return laid(shapes, named, sheet, **recipe)[levels("indigo")]


class TestHidden:
    """What is behind a shape, and what is not."""

    def test_a_stem_stops_at_a_petal_and_goes_on_beyond_it(self, sheet: Sheet) -> None:
        """No ink inside it, and what is outside is the ink that is there with no petal."""
        whole, cut = ink([STEM], {}, sheet), ink([STEM, petal()], {}, sheet)
        assert whole[55, 52:98].min() > 0.5
        assert cut[:, 50:100].max() == 0.0
        assert np.array_equal(cut[:, :50], whole[:, :50])
        assert np.array_equal(cut[:, 100:], whole[:, 100:])

    @pytest.mark.parametrize(
        ("shapes", "parts"),
        [
            ([petal(), STEM], {}),
            ([STEM, petal(fill_opacity=0.9)], {}),
            ([STEM, petal(fill=None)], {}),
            ([STEM, petal()], {".petal": Handling(fill="none")}),
            ([STEM, petal()], {".petal": Handling(leave_out=True)}),
        ],
        ids=["in front", "translucent", "no fill", "fill not laid", "left out"],
    )
    def test_what_hides_nothing(self, shapes: list[Shape], parts: Parts, sheet: Sheet) -> None:
        """The stem is all there."""
        assert np.array_equal(ink(shapes, parts, sheet), ink([STEM], {}, sheet))

    def test_bare_paper_is_reserved(self, sheet: Sheet) -> None:
        """A white petal is laid in nothing, and hides the stem all the same."""
        cut = ink([STEM, petal()], {".petal": Handling(body=0.0)}, sheet)
        assert cut[:, 50:100].max() == 0.0

    def test_a_shape_does_not_hide_its_own_outline(self, sheet: Sheet) -> None:
        """Its line is as wide inside its edge as outside it."""
        own = petal(stroke=RED, stroke_width=6.0)
        bare = dataclasses.replace(own, fill=None)
        assert np.array_equal(ink([own], {}, sheet), ink([bare], {}, sheet))

    def test_two_that_meet_stop_each_at_its_own(self, sheet: Sheet) -> None:
        """A petal's vein runs over the petal, as far as the next one, where the stem is hidden."""
        vein = dataclasses.replace(line(55.0, 2.0), classes=("vein",))
        near = box(80, 25, 120, 85, fill=GREEN)
        cut = ink([STEM, petal(), vein, near], {}, sheet)
        assert cut[55, 52:78].min() > 0.5
        assert cut[53, 52:78].max() == 0.0
        assert cut[:, 82:118].max() == 0.0
        assert cut[53, 20:48].mean() > 0.5

    def test_a_stroke_laid_by_a_function_is_cut_as_well(self, sheet: Sheet) -> None:
        """The function is given the whole line and what is hidden is taken from what it lays."""
        given = []

        def lay(lines, width, sheet, seed):
            given.extend(lines)
            return ink_lines(lines, Pen.ruling(width), sheet, seed=seed)

        cut = ink([STEM, petal()], {"*": Handling(ink="indigo", stroke=lay)}, sheet)
        assert (len(given), np.ptp(given[0][:, 0])) == (1, 120.0)
        assert cut[:, 50:100].max() == 0.0
        assert cut[55, 20:48].min() > 0.5


class TestJoin:
    """How a stroke and what is in front of it meet."""

    @pytest.mark.parametrize(("gap", "stops"), [(0.0, 50), (4.0, 46), (-4.0, 54)])
    def test_a_line_stops_short_or_runs_in(self, gap: float, stops: int, sheet: Sheet) -> None:
        """By the length it is given, on either side."""
        cut = ink(
            [STEM, petal()], {"*": Handling(ink="indigo", brush="ruling", line_gap_px=gap)}, sheet
        )
        inked = np.flatnonzero(cut[55] > 0.25)
        assert abs(inked[inked < 75].max() + 1 - stops) <= 1
        assert abs(inked[inked > 75].min() - (150 - stops)) <= 1

    def test_the_gap_is_a_length_of_the_full_size_picture(self) -> None:
        """At half the size it is half as many pixels."""
        half = Sheet(w=W, h=H, gran_px=4.0, seed=1, scale=0.5)
        cut = ink(
            [STEM, petal()], {"*": Handling(ink="indigo", brush="ruling", line_gap_px=12.0)}, half
        )
        inked = np.flatnonzero(cut[55] > 0.25)
        assert abs(inked[inked < 75].max() + 1 - 44) <= 1

    def test_it_stops_at_the_outline_wherever_the_colour_went(self, sheet: Sheet) -> None:
        """The petal's outline is set down well off its colour, and the stem comes up to the outline."""
        front = petal(stroke=RED, stroke_width=1.0)
        parts: Parts = {
            "*": Handling(ink="indigo", brush="ruling"),
            ".petal": Handling(
                pigment="sap_green",
                ink="burnt_sienna",
                loose_line=Looseness(shift_px=5.0),
                loose_colour=Looseness(shift_px=5.0),
            ),
        }
        found = laid([STEM, front], parts, sheet, seed=4)
        outline = np.flatnonzero(found[levels("burnt_sienna")][40] > 0.25)
        stem = np.flatnonzero(found[levels("indigo")][55] > 0.25)
        colour = np.flatnonzero(found[levels("sap_green")][40] > 0.25)
        assert abs(stem[stem < 75].max() - outline.min()) <= 1
        assert abs(stem[stem > 75].min() - outline.max()) <= 1
        assert abs(colour.min() - outline.min()) > 3

    @pytest.mark.parametrize(
        "loose",
        [Looseness(), Looseness(sway_px=3.0, shift_px=1.0, corner_px=4.0)],
        ids=["ruled", "loose"],
    )
    def test_a_border_two_shapes_share_is_not_cut_down_its_length(
        self, loose: Looseness, sheet: Sheet
    ) -> None:
        """It is drawn once, with the first of them, and is as wide as the second has it."""
        left = box(30, 25, 70, 85, fill=GREEN, stroke=RED, stroke_width=5.0)
        right = box(70, 25, 110, 85, fill=GREEN, stroke=RED, stroke_width=5.0)
        clear = dataclasses.replace(right, fill=None)
        parts: Parts = {"*": dataclasses.replace(PLAIN, loose_line=loose)}
        whole = ink([left, clear], parts, sheet, share_edges=True)
        assert whole[55, 60:80].sum() > 3
        assert np.array_equal(ink([left, right], parts, sheet, share_edges=True), whole)


class TestWidths:
    """Outlines and the lines within them."""

    @pytest.mark.parametrize("together", [True, False], ids=["one shape", "two"])
    def test_open_lines_may_be_finer_than_the_outline(self, together: bool, sheet: Sheet) -> None:
        """A vein is half as wide as the outline, in one path with it or in one of its own."""
        ring = petal(stroke=RED, stroke_width=6.0)
        vein = dataclasses.replace(line(55.0, 6.0), lines=[[(60.0, 55.0), (90.0, 55.0)]])
        both = dataclasses.replace(ring, lines=[*ring.lines, *vein.lines])
        shapes = [both] if together else [ring, vein]
        found = ink(shapes, {"*": FINER_INSIDE}, sheet)
        inside, outline = (found[rows, 70:80].sum() for rows in (slice(45, 65), slice(15, 35)))
        assert inside / outline == pytest.approx(0.5, abs=0.04)

    def test_an_open_line_round_a_fill_is_an_outline(self, sheet: Sheet) -> None:
        """A path that was never closed is as wide as one that was."""
        edge = Shape.from_points(
            [[[50, 25], [100, 25], [100, 85]]], fill=GREEN, stroke=RED, stroke_width=6.0
        )
        assert np.array_equal(
            ink([edge], {"*": FINER_INSIDE}, sheet), ink([edge], {"*": PLAIN}, sheet)
        )


def test_a_line_and_its_dashes_are_gone_over_once(sheet: Sheet) -> None:
    """However often others are: a second pass would lay its dashes in the gaps of the first."""
    dashed = dataclasses.replace(line(55.0), dashes=(8.0, 8.0))
    parts: Parts = {
        "*": Handling(ink="indigo", brush="ruling", loose_line=Looseness(again=1.0, again_px=6.0))
    }
    assert np.array_equal(ink([dashed], parts, sheet), ink([dashed], {}, sheet))
    assert not np.array_equal(ink([line(55.0)], parts, sheet), ink([line(55.0)], {}, sheet))
