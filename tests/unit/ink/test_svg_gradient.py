"""Gradients read from an SVG file: where each lies on the canvas and what it is made of."""

import math

import numpy as np
import pytest

from pyntpot.ink import Colour, Gradient, placed, vary, warp
from pyntpot.ink.shape_moving import Variation

from support.svg import read_body

STOPS = '<stop offset="0" stop-color="red"/><stop offset="1" stop-color="blue"/>'
BOX = '<path d="M 20 10 h 40 v 60 h -40 z" fill="url(#g)"/>'


def filled(tmp_path, gradient, shape=BOX):
    """The one shape of a drawing with a gradient in it."""
    (found,) = read_body(tmp_path, gradient + shape)
    return found


def along(gradient, x, y):
    """How far from its first colour to its second a gradient has come at a canvas point."""
    a, b, c, d, e, f = gradient.to_unit
    across, down = a * x + c * y + e, b * x + d * y + f
    return math.hypot(across, down) if gradient.radial else across


class TestWhereItLies:
    """A gradient's 0 and its 1 land where the SVG specification puts them."""

    @pytest.mark.parametrize(
        ("attributes", "start", "end"),
        [
            ("", (20, 33), (60, 5)),
            ('x2="0" y2="1"', (50, 10), (3, 70)),
            ('x1="25%" x2=".75"', (30, 0), (50, 0)),
            ('gradientUnits="userSpaceOnUse" x1="10" x2="90"', (10, 0), (90, 50)),
            ('gradientUnits="userSpaceOnUse" x1="10%" x2="50%"', (10, 0), (50, 50)),
            (
                'gradientUnits="userSpaceOnUse" x2="10px" gradientTransform="scale(3)"',
                (0, 0),
                (30, 9),
            ),
            ('gradientTransform="rotate(90)"', (21, 10), (52, 70)),
        ],
    )
    def test_a_linear_one(self, tmp_path, attributes, start, end):
        """Each pair of points on the canvas is at its start and its end."""
        text = f'<linearGradient id="g" {attributes}>{STOPS}</linearGradient>'
        gradient = filled(tmp_path, text).gradient
        assert not gradient.radial
        assert along(gradient, *start) == pytest.approx(0, abs=1e-9)
        assert along(gradient, *end) == pytest.approx(1)

    @pytest.mark.parametrize(
        ("attributes", "centre", "rims"),
        [
            ("", (40, 40), [(60, 40), (40, 70), (40, 10)]),
            ('cx="0" cy="0" r="1" fx="0"', (20, 10), [(60, 10), (20, 70)]),
            (
                'gradientUnits="userSpaceOnUse" cx="30" cy="50%" r="10%"',
                (30, 50),
                [(40, 50), (30, 40)],
            ),
        ],
    )
    def test_a_radial_one(self, tmp_path, attributes, centre, rims):
        """It is 0 at its centre and 1 at its rim, which is an ellipse in a box that is not square."""
        text = f'<radialGradient id="g" {attributes}>{STOPS}</radialGradient>'
        gradient = filled(tmp_path, text).gradient
        assert gradient.radial
        assert along(gradient, *centre) == pytest.approx(0, abs=1e-9)
        assert [along(gradient, *rim) for rim in rims] == pytest.approx([1] * len(rims))

    def test_it_goes_with_the_transforms_of_its_shape(self, tmp_path):
        """A box turned a quarter turn has its gradient run down the canvas."""
        text = f'<linearGradient id="g">{STOPS}</linearGradient>'
        shape = '<g transform="translate(90 0) rotate(90)"><path fill="url(#g)" d="M 20 10 h 40 v 60 h -40 z"/></g>'
        gradient = filled(tmp_path, text, shape).gradient
        assert along(gradient, 50, 20) == pytest.approx(0, abs=1e-9)
        assert along(gradient, 70, 60) == pytest.approx(1)


class TestWhatItIsMadeOf:
    """Stops, and what one gradient takes from another."""

    def test_the_stops(self, tmp_path):
        """Their colours and opacities, by attribute, style or rule, each no nearer than the last."""
        text = (
            "<style>.pale{stop-opacity:.25}</style>"
            '<linearGradient id="g"><stop offset="20%" stop-color="#ff000080"/><title/>'
            '<stop class="pale" offset=".1" style="stop-color:Blue"/><stop offset="7"/>'
            "</linearGradient>"
        )
        stops = filled(tmp_path, text).gradient.stops
        assert [(place, colour) for place, colour, _ in stops] == [
            (0.2, "#ff0000"),
            (0.2, "#0000ff"),
            (1.0, "#000000"),
        ]
        assert [opacity for _, _, opacity in stops] == pytest.approx([128 / 255, 0.25, 1.0])

    def test_one_takes_from_another(self, tmp_path):
        """Stops and units come by `href`; what it says itself stands."""
        text = (
            '<linearGradient id="g" href="#far" x1="30"/>'
            f'<radialGradient id="stops">{STOPS}</radialGradient>'
            '<linearGradient id="far" gradientUnits="userSpaceOnUse" x1="5" x2="50" href="#stops"/>'
        )
        gradient = filled(tmp_path, text).gradient
        assert not gradient.radial
        assert [colour for _, colour, _ in gradient.stops] == ["#ff0000", "#0000ff"]
        assert along(gradient, 30, 0) == pytest.approx(0, abs=1e-9)
        assert along(gradient, 50, 0) == pytest.approx(1)

    def test_a_fill_is_the_mean_for_whatever_reads_only_that(self, tmp_path):
        """Half red and half blue is purple, and the opacity is the shape's own."""
        text = f'<linearGradient id="g">{STOPS}</linearGradient>'
        shape = filled(tmp_path, text, BOX.replace("fill=", 'fill-opacity="0.5" fill='))
        assert (shape.fill, shape.fill_opacity) == ("#800080", 0.5)

    @pytest.mark.parametrize(
        ("gradient", "shape", "fill"),
        [
            ('<linearGradient id="g"/>', BOX, None),
            (f'<linearGradient id="g">{STOPS}</linearGradient>', BOX.replace("v 60", ""), None),
            (f'<linearGradient id="g" x2="0">{STOPS}</linearGradient>', BOX, "#0000ff"),
            (f'<radialGradient id="g" r="0">{STOPS}</radialGradient>', BOX, "#0000ff"),
        ],
        ids=["no stops", "no height", "no length", "no radius"],
    )
    def test_one_with_nothing_to_run_along(self, tmp_path, gradient, shape, fill):
        """It is no fill, or its last colour, as SVG has it."""
        found = filled(tmp_path, gradient, shape.replace("fill=", 'stroke="red" fill='))
        assert (found.fill, found.gradient) == (fill, None)


class TestRefused:
    """What would be painted wrong, or never come to an end."""

    @pytest.mark.parametrize(
        ("gradient", "found"),
        [
            ('<linearGradient id="g" href="#g"/>', "a gradient refers back to itself"),
            (
                '<linearGradient id="g" href="#b"/><linearGradient id="b" href="#g"/>',
                "a gradient refers back to itself",
            ),
            ('<linearGradient id="g" href="#b"/>', "<linearGradient> refers to '#b', which is not"),
            ('<g id="g"/>', "a fill of <g> is not supported"),
            ('<linearGradient id="g" spreadMethod="reflect"/>', "spreadMethod 'reflect' is not"),
            (f'<radialGradient id="g" fx=".2">{STOPS}</radialGradient>', "focus is off its centre"),
            (f'<radialGradient id="g" fr=".2">{STOPS}</radialGradient>', "focus is off its centre"),
            (f'<radialGradient id="g" r="-1">{STOPS}</radialGradient>', "r is negative: -1"),
            (
                f'<linearGradient id="g" gradientUnits="box">{STOPS}</linearGradient>',
                "gradientUnits is not a value SVG has: 'box'",
            ),
            (
                f'<linearGradient id="g" gradientTransform="scale(0)">{STOPS}</linearGradient>',
                "a gradientTransform squeezes the gradient flat",
            ),
            (f'<linearGradient id="g" x1="1mm">{STOPS}</linearGradient>', "'mm' is not a number"),
            (
                f'<linearGradient id="g">{"<stop/>" * 65}</linearGradient>',
                "a gradient has more than 64 stops",
            ),
            (
                '<linearGradient id="g"><stop stop-color="bluish"/></linearGradient>',
                "stop-color is not a colour this reads: 'bluish'",
            ),
        ],
    )
    def test_a_gradient_that_is_not_read(self, tmp_path, gradient, found):
        """Each is refused with its own message."""
        with pytest.raises(ValueError) as caught:
            filled(tmp_path, gradient)
        assert found in str(caught.value)

    def test_sixty_four_stops_are_read(self, tmp_path):
        """The most there may be."""
        text = f'<linearGradient id="g">{"<stop/>" * 64}</linearGradient>'
        assert len(filled(tmp_path, text).gradient.stops) == 64


class TestShares:
    """A gradient as a wash of each of its colours."""

    def test_each_colour_thins_as_the_next_thickens(self):
        """At the middle of the first of two stretches the shares are half and half, read at the pixel."""
        stops = (
            (0.0, Colour("#ff0000"), 1.0),
            (0.5, Colour("#00ff00"), 1.0),
            (1.0, Colour("#0000ff"), 0.5),
        )
        gradient = Gradient(stops=stops, to_unit=(0.01, 0, 0, 0.01, 0, 0))
        red, green, blue = (share for _, share in gradient.shares(w=120, h=2))
        assert red.shape == (2, 120)
        assert red.dtype == np.float32
        assert [float(share[0, 24]) for share in (red, green, blue)] == pytest.approx(
            [0.51, 0.49, 0.0]
        )
        assert [float(share[1, 110]) for share in (red, green, blue)] == pytest.approx([0, 0, 0.5])

    def test_a_radial_one_goes_outward(self):
        """The share of the outer colour is the distance from the centre."""
        stops = ((0.0, Colour("#ff0000"), 1.0), (1.0, Colour("#0000ff"), 1.0))
        gradient = Gradient(stops=stops, to_unit=(0.1, 0, 0, 0.1, -1, -1), radial=True)
        _, (_, outer) = gradient.shares(w=20, h=20)
        assert outer[9, 13] == pytest.approx(math.hypot(0.05, 0.35))
        assert outer[0, 0] == 1.0

    def test_white_is_the_paper_and_what_is_not_there_is_nothing(self):
        """Neither has a wash, and the colour between them keeps its own share."""
        stops = (
            (0.0, Colour("#fff8f0"), 1.0),
            (0.5, Colour("#ff0000"), 1.0),
            (1.0, Colour("#0000ff"), 0.0),
        )
        gradient = Gradient(stops=stops, to_unit=(0.1, 0, 0, 0, 0, 0))
        ((colour, share),) = gradient.shares(w=10, h=1)
        assert colour == "#ff0000"
        assert share[0, [0, 4, 9]] == pytest.approx([0.1, 0.9, 0.1])

    def test_a_step_is_a_step(self):
        """Two stops at one place change from one pixel to the next."""
        stops = ((0.5, Colour("#ff0000"), 1.0), (0.5, Colour("#0000ff"), 1.0))
        gradient = Gradient(stops=stops, to_unit=(0.1, 0, 0, 0, 0, 0))
        red, blue = (share[0].tolist() for _, share in gradient.shares(w=10, h=1))
        assert red == [1.0] * 5 + [0.0] * 5
        assert blue == [0.0] * 5 + [1.0] * 5

    @pytest.mark.parametrize(
        ("stops", "matrix"),
        [
            ((), (1, 0, 0, 1, 0, 0)),
            (((0.5, Colour("#ff0000"), 1.0), (0.2, Colour("#ff0000"), 1.0)), (1, 0, 0, 1, 0, 0)),
            (((0.0, Colour("#ff0000"), 1.2),), (1, 0, 0, 1, 0, 0)),
            (((1.5, Colour("#ff0000"), 1.0),), (1, 0, 0, 1, 0, 0)),
            (((0.0, Colour("#ff0000"), 1.0),) * 65, (1, 0, 0, 1, 0, 0)),
            (((0.0, Colour("#ff0000"), 1.0),), (1, 0, 0, 1, 0, math.inf)),
            (((0.0, Colour("#ff0000"), 1.0),), (1, 0, 0, 1)),
        ],
        ids=["none", "backwards", "too opaque", "past 1", "too many", "endless", "too short"],
    )
    def test_one_that_means_nothing_is_refused(self, stops, matrix):
        """What cannot be laid is refused when it is made."""
        with pytest.raises(ValueError):
            Gradient(stops=stops, to_unit=matrix)


class TestGoingWithItsShape:
    """A gradient stays where it was on its shape when the shape is moved."""

    def test_placed_turned_and_stretched(self, tmp_path):
        """The box's left side is still 0 and its right side still 1."""
        text = f'<linearGradient id="g">{STOPS}</linearGradient>'
        shape = filled(tmp_path, text)
        (moved,) = placed([shape], to=(500, 40), about=(20, 10), turn_deg=90, scale=(2, 3))
        assert along(moved.gradient, 500, 40) == pytest.approx(0, abs=1e-9)
        assert along(moved.gradient, 450, 120) == pytest.approx(1)
        assert along(shape.gradient, 60, 3) == pytest.approx(1)

    @pytest.mark.parametrize("how", ["varied", "warped"])
    def test_varied_and_warped(self, tmp_path, how):
        """Each corner of the box has within a tenth of the colour it had."""
        text = f'<linearGradient id="g">{STOPS}</linearGradient>'
        shape = filled(tmp_path, text)
        if how == "varied":
            change = Variation(turn_deg=20, shift_px=30, scale=0.2, bend_deg=10)
            (moved,) = vary([shape], change, seed=4)
        else:
            (moved,) = warp([shape], by_px=6, cell_px=120, seed=4)
        points = np.array(moved.lines[0])
        far = np.abs(points - np.array(shape.lines[0])[0]).max()
        assert far > 5
        at = [along(moved.gradient, *points[i]) for i in (0, -1)]
        assert at == pytest.approx([0, 0], abs=0.1)
        assert max(along(moved.gradient, *point) for point in points) == pytest.approx(1, abs=0.1)
