"""Where a drawing's outlines land: every element and path command, transforms and the fit."""

import math
from itertools import pairwise

import pytest
from fontTools.misc.transform import Transform

from pyntpot.ink import read_svg
from pyntpot.ink.flatten import MAX_POINTS
from pyntpot.ink.polyline import foot_on
from pyntpot.ink.svg_outline import LinePen, stretch

from support.svg import drawing, read_body, read_text


def one_line(tmp_path, body, **options):
    """The only line of the only shape of a drawing."""
    (shape,) = read_body(tmp_path, body, **options)
    (line,) = shape.lines
    return line


class TestPaths:
    """A `path` is read command by command, curves flattened."""

    @pytest.mark.parametrize(
        ("d", "line"),
        [
            ("M 10 10 L 20 10 L 20 30", [(10, 10), (20, 10), (20, 30)]),
            ("m 10 10 10 0 0 20", [(10, 10), (20, 10), (20, 30)]),
            ("M 10 10 H 20 V 30 h -5 v -5", [(10, 10), (20, 10), (20, 30), (15, 30), (15, 25)]),
            ("M 10 10 L 20 10 L 20 30 Z", [(10, 10), (20, 10), (20, 30), (10, 10)]),
            ("M 10 10 L 20 10 L 10 10 Z", [(10, 10), (20, 10), (10, 10)]),
            ("M 10 10 L 10 10 L 20 10", [(10, 10), (20, 10)]),
        ],
        ids=["absolute", "relative", "level and upright", "closed", "closed already", "repeated"],
    )
    def test_straight_commands(self, tmp_path, d, line):
        """Each straight command lands on its pinned points."""
        assert one_line(tmp_path, f'<path d="{d}"/>') == line

    def test_each_subpath_is_a_line(self, tmp_path):
        """A second moveto starts a line, a drawing on after Z starts one where the last began."""
        (shape,) = read_body(tmp_path, '<path d="M 1 1 h 5 v 5 z l -1 -1 M 50 50 h 9"/>')
        assert shape.lines == [
            [(1, 1), (6, 1), (6, 6), (1, 1)],
            [(1, 1), (0, 0)],
            [(50, 50), (59, 50)],
        ]

    def test_a_subpath_of_one_point_is_dropped(self, tmp_path):
        """A moveto with nothing after it draws no line."""
        assert one_line(tmp_path, '<path d="M 90 90 M 1 1 h 5 M 3 3 z"/>') == [(1, 1), (6, 1)]

    @pytest.mark.parametrize(
        ("d", "middle"),
        [
            ("M 0 0 C 0 40 40 40 40 0", (20, 30)),
            ("M 0 0 c 0 40 40 40 40 0", (20, 30)),
            ("M 0 0 Q 20 40 40 0", (20, 20)),
            ("M 0 50 Q 0 50 10 50 T 50 50", (24.375, 50)),
            ("M 0 50 Q 20 90 40 50 T 80 50", (60, 30)),
            ("M 0 50 C 0 50 20 90 40 50 S 80 50 80 50", (67.5, 35)),
            ("M 0 50 A 20 20 0 0 1 40 50", (20, 30)),
            ("M 0 50 a 20 20 0 0 0 40 0", (20, 70)),
            ("M 40 40 A 20 20 0 1 0 60 60", (25.857864, 74.142136)),
            ("M 40 40 A 20 20 0 0 0 60 60", (45.857864, 54.142136)),
        ],
        ids=["C", "c", "Q", "T level", "T", "S", "A", "a", "A large", "A small"],
    )
    def test_curves_pass_their_middle(self, tmp_path, d, middle):
        """Each curve command passes within its tolerance of a point worked out by hand."""
        line = one_line(tmp_path, f'<path d="{d}"/>', tolerance=1e-3)
        assert foot_on(middle, line)[0] <= 1e-3

    def test_a_million_points_are_allowed_and_no_more(self):
        """An outline is given those that the outlines before it have left."""
        pen = LinePen(Transform(), 0.1, MAX_POINTS - 2)
        pen.moveTo((1.0, 1.0))
        pen.lineTo((5.0, 1.0))
        assert pen.lines() == [[(1.0, 1.0), (5.0, 1.0)]]
        with pytest.raises(ValueError, match="the drawing needs more than 1000000 points"):
            pen.lineTo((9.0, 1.0))

    def test_a_looser_tolerance_gives_fewer_points(self, tmp_path):
        """A quarter of the tolerance doubles the pieces."""
        body = '<path d="M 0 0 C 0 100 100 100 100 0"/>'
        coarse, fine = (len(one_line(tmp_path, body, tolerance=t)) - 1 for t in (0.4, 0.1))
        assert (coarse, fine) == (17, 33)

    def test_the_tolerance_is_measured_on_the_canvas(self, tmp_path):
        """A curve drawn small and scaled up is cut as finely as one drawn large."""
        large = one_line(tmp_path, '<path d="M 0 0 C 0 100 100 100 100 0"/>')
        small = one_line(tmp_path, '<path transform="scale(100)" d="M 0 0 C 0 1 1 1 1 0"/>')
        assert len(small) == len(large)
        assert small == [pytest.approx(p) for p in large]


class TestBasicShapes:
    """The basic shapes are the outlines SVG makes them equal to."""

    @pytest.mark.parametrize(
        ("body", "line"),
        [
            (
                '<rect x="10" y="20" width="30" height="40"/>',
                [(10, 20), (40, 20), (40, 60), (10, 60), (10, 20)],
            ),
            ('<rect width="5" height="6"/>', [(0, 0), (5, 0), (5, 6), (0, 6), (0, 0)]),
            ('<line x1="1" y1="2" x2="3" y2="4" stroke="red"/>', [(1, 2), (3, 4)]),
            ('<polyline points="1,2 3,4 5,2"/>', [(1, 2), (3, 4), (5, 2)]),
            ('<polygon points="1,2 3,4 5,2"/>', [(1, 2), (3, 4), (5, 2), (1, 2)]),
        ],
        ids=["rect", "rect at the origin", "line", "polyline", "polygon"],
    )
    def test_straight_shapes(self, tmp_path, body, line):
        """Each straight shape lands on its pinned points."""
        assert one_line(tmp_path, body) == line

    @pytest.mark.parametrize(
        ("body", "centre", "radii"),
        [
            ('<circle cx="50" cy="40" r="20"/>', (50, 40), (20, 20)),
            ('<circle r="20"/>', (0, 0), (20, 20)),
            ('<ellipse cx="50" cy="40" rx="30" ry="10"/>', (50, 40), (30, 10)),
        ],
        ids=["circle", "circle at the origin", "ellipse"],
    )
    def test_round_shapes(self, tmp_path, body, centre, radii):
        """Every point is on the ellipse, all four sides are reached, and the line closes."""
        line = one_line(tmp_path, body)
        scaled = [((x - centre[0]) / radii[0], (y - centre[1]) / radii[1]) for x, y in line]
        assert [math.hypot(*p) for p in scaled] == pytest.approx([1] * len(line))
        assert {(1, 0), (0, 1), (-1, 0), (0, -1)} <= set(scaled)
        assert line[0] == line[-1]
        assert scaled[1][1] > 0, "it turns from x towards y"

    @pytest.mark.parametrize(
        ("radii", "corner"),
        [
            ('rx="4" ry="8"', (4, 8)),
            ('rx="4"', (4, 4)),
            ('ry="8"', (8, 8)),
            ('rx="auto" ry="8"', (8, 8)),
            ('rx="99" ry="8"', (20, 8)),
            ('rx="4" ry="99"', (4, 30)),
        ],
        ids=["both", "rx alone", "ry alone", "auto", "wide", "tall"],
    )
    def test_rounded_corners(self, tmp_path, radii, corner):
        """A corner's radii stand in for each other and stop at half a side."""
        line = one_line(tmp_path, f'<rect x="10" y="20" width="40" height="60" {radii}/>')
        rx, ry = corner
        ends = {
            (10 + rx, 20),
            (50 - rx, 20),
            (50, 20 + ry),
            (50, 80 - ry),
            (50 - rx, 80),
            (10 + rx, 80),
            (10, 80 - ry),
            (10, 20 + ry),
        }
        assert ends <= set(line)
        assert min(x for x, _ in line) == 10
        assert max(x for x, _ in line) == 50
        assert min(y for _, y in line) == 20
        assert max(y for _, y in line) == 80
        assert line[0] == line[-1]
        # Each corner is a quarter of an ellipse about its own centre, bulging outwards.
        for x, y in line:
            across, down = abs(x - 30) - (20 - rx), abs(y - 50) - (30 - ry)
            if across > 0 and down > 0:
                assert math.hypot(across / rx, down / ry) == pytest.approx(1)
        area = sum(a[0] * b[1] - b[0] * a[1] for a, b in pairwise(line)) / 2
        assert area == pytest.approx(40 * 60 - (4 - math.pi) * rx * ry, rel=0.01)

    @pytest.mark.parametrize(
        "body",
        [
            "<path/>",
            '<path d=""/>',
            "<polygon/>",
            '<polyline points=" "/>',
            '<polygon points="3 3"/>',
            '<rect width="5"/>',
            '<rect height="5"/>',
            "<circle/>",
            '<ellipse rx="5"/>',
            '<ellipse ry="5"/>',
            '<line stroke="red"/>',
        ],
    )
    def test_a_shape_with_no_extent_is_left_out(self, tmp_path, body):
        """A shape missing what gives it a size draws nothing, as in SVG."""
        assert read_body(tmp_path, body) == []


def test_the_most_a_transform_stretches():
    """The stretch is the larger singular value: 5.465 for the matrix of 1, 2, 3 and 4."""
    assert stretch(Transform(1, 2, 3, 4, 50, 60)) == pytest.approx(5.4649857)


class TestTransforms:
    """Transforms nest, each applied inside the one around it."""

    def test_groups_nest(self, tmp_path):
        """A shape's own transform comes first, then its group's, then the outer group's."""
        body = (
            '<g transform="translate(10 20)"><g transform="scale(2)">'
            '<path transform="translate(1)" d="M 0 0 h 5"/></g>'
            '<path d="M 0 0 h 5"/></g><path d="M 0 0 h 5"/>'
        )
        assert [s.lines[0] for s in read_body(tmp_path, body)] == [
            [(12, 20), (22, 20)],
            [(10, 20), (15, 20)],
            [(0, 0), (5, 0)],
        ]

    def test_a_flattening_transform_draws_nothing(self, tmp_path):
        """A transform with no area turns its element off, as in SVG."""
        assert read_body(tmp_path, '<path transform="scale(0 1)" d="M 0 0 h 5 v 5"/>') == []

    @pytest.mark.parametrize(
        ("transform", "width"),
        [("scale(-2 8)", 12), ("matrix(5 2 8 5 0 0)", 9), ("rotate(30)", 3)],
        ids=["mirrored", "sheared", "turned"],
    )
    def test_a_stroke_scales_by_the_mean_stretch(self, tmp_path, transform, width):
        """A stroke of 3 widens by the root of what the transform does to an area."""
        body = f'<path transform="{transform}" stroke="red" stroke-width="3" d="M 0 0 h 5"/>'
        assert read_body(tmp_path, body)[0].stroke_width == pytest.approx(width)


class TestFit:
    """The drawing's box is scaled to the canvas inside the margin, and centred."""

    BODY = '<path stroke="red" stroke-width="2" d="M 10 20 L 30 30"/>'

    @pytest.mark.parametrize(
        ("box", "canvas", "margin", "line"),
        [
            ('viewBox="10 20 20 10"', (200, 100), 0, [(0, 0), (200, 100)]),
            ('viewBox="10 20 20 10"', (200, 200), 0, [(0, 50), (200, 150)]),
            ('viewBox="10 20 20 10"', (400, 100), 0, [(100, 0), (300, 100)]),
            ('viewBox="10 20 20 10"', (220, 120), 10, [(10, 10), (210, 110)]),
            ('viewBox="10 20 20 10"', (220, 200), 10, [(10, 50), (210, 150)]),
            ('viewBox="10 20 20 10"', (400, 120), 10, [(100, 10), (300, 110)]),
            ('viewBox="10,20,20,10" width="5cm"', (200, 100), 0, [(0, 0), (200, 100)]),
            ('width="40px" height="40"', (80, 80), 0, [(20, 40), (60, 60)]),
        ],
        ids=[
            "exact",
            "tall canvas",
            "wide canvas",
            "margin",
            "tall margin",
            "wide margin",
            "size unread",
            "no viewBox",
        ],
    )
    def test_where_the_box_lands(self, tmp_path, box, canvas, margin, line):
        """The box's corners land on their pinned pixels and the stroke scales with them."""
        path = tmp_path / "fit.svg"
        path.write_text(drawing(self.BODY, f'xmlns="http://www.w3.org/2000/svg" {box}'))
        (shape,) = read_svg(path, w=canvas[0], h=canvas[1], margin=margin)
        assert shape.lines == [[pytest.approx(p) for p in line]]
        assert shape.stroke_width == pytest.approx(2 * (line[1][0] - line[0][0]) / 20)

    @pytest.mark.parametrize(
        ("options", "found"),
        [
            ({"w": 0, "h": 5}, "a canvas is at least 1 by 1, got w=0, h=5"),
            ({"w": 5, "h": 0}, "a canvas is at least 1 by 1, got w=5, h=0"),
            ({"w": 9, "h": 5, "margin": 2.5}, "a margin of 2.5 leaves no room on a canvas 9 by 5"),
            ({"w": 9, "h": 5, "margin": -1}, "a margin of -1 leaves no room on a canvas 9 by 5"),
            ({"w": 9, "h": 5, "tolerance": 0}, "the tolerance is a distance above 0, got 0"),
            (
                {"w": 9, "h": 5, "tolerance": math.inf},
                "the tolerance is a distance above 0, got inf",
            ),
            (
                {"w": 9, "h": 5, "tolerance": math.nan},
                "the tolerance is a distance above 0, got nan",
            ),
        ],
    )
    def test_a_canvas_that_cannot_hold_a_drawing_is_refused(self, tmp_path, options, found):
        """Each bad option is named before the file is opened."""
        with pytest.raises(ValueError) as caught:
            read_svg(tmp_path / "absent.svg", **options)
        assert str(caught.value) == found

    def test_a_canvas_of_one_pixel_holds_a_drawing(self, tmp_path):
        """One pixel is enough of a canvas."""
        path = tmp_path / "small.svg"
        path.write_text(drawing('<rect width="100" height="100"/>'))
        assert read_svg(path, w=1, h=1)[0].lines[0][2] == (1, 1)

    def test_a_margin_may_leave_one_pixel(self, tmp_path):
        """A margin of 2 on a canvas 5 high leaves a pixel, which holds a box under 1 across."""
        path = tmp_path / "small.svg"
        path.write_text(
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 .5 .5"><path d="M0 0H.5V.5"/></svg>'
        )
        (shape,) = read_svg(path, w=9, h=5, margin=2)
        assert shape.lines == [[(4, 2), (5, 2), (5, 3)]]

    def test_a_missing_file_is_an_os_error(self, tmp_path):
        """A file that is not there raises what opening it raises."""
        with pytest.raises(FileNotFoundError):
            read_svg(tmp_path / "absent.svg", w=5, h=5)


def test_a_line_break_in_path_data_is_white_space(tmp_path):
    """Path data wrapped over lines, as editors write it, reads as one list."""
    (shape,) = read_text(tmp_path, drawing('<path d="M 1 2\n\t3 4\r\n 5 9"/>'))
    assert shape.lines == [[(1, 2), (3, 4), (5, 9)]]
