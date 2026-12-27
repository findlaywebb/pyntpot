"""`paint_drawing` lays a drawing's fills as washes and its strokes as ink."""

import dataclasses
from typing import Any

import numpy as np
import pytest

from pyntpot.ink import (
    PIGMENT_REGISTRY,
    PIGMENTS,
    TRANSPARENCY,
    Canvas,
    Colour,
    Gradient,
    PaperStyle,
    PigmentLayer,
    Shape,
    Sheet,
    composite,
    paint_drawing,
    paper_plate,
    rgb,
    wash,
)

W, H = 96, 64


def _box(x0: float, y0: float, x1: float, y1: float, fill: str) -> Shape:
    """A filled rectangle."""
    ring = [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)]
    return Shape(lines=[ring], fill=Colour(fill))


def _line(classes: tuple[str, ...] = (), width: float = 8.0, *ys: float) -> Shape:
    """A black stroke straight across, or one at each height given."""
    lines = [[(8.0, y), (88.0, y)] for y in ys or (32.0,)]
    return Shape(lines=lines, stroke=Colour("#000000"), stroke_width=width, classes=classes)


def _paint(*shapes: Shape, **options) -> np.ndarray:
    """The shapes painted on the test's canvas."""
    return paint_drawing(shapes, w=W, h=H, **options)


def _moved(one: np.ndarray, other: np.ndarray) -> np.ndarray:
    """Where two pictures differ by more than a whisker."""
    return np.abs(one - other).max(axis=-1) > 0.02


class TestWashes:
    """A fill is a wash in the nearest pigment, round what lies in front."""

    def test_a_fill_is_washed_in_its_colour_inside_its_outline(self):
        """A green box is green inside and leaves the paper away from it alone."""
        paper, painted = _paint(), _paint(_box(20, 10, 70, 50, "#4f7d36"))
        red, green, blue = painted[30, 45]
        assert green > red > blue
        assert not _moved(paper, painted)[:, 80:].any()

    def test_a_far_shape_does_not_show_through_a_near_one(self):
        """Deep in the near box the picture is the near box's own, whatever lies behind it."""
        near = _box(30, 10, 90, 54, "#d9c178")
        alone, over = _paint(near), _paint(_box(4, 10, 60, 54, "#26337a"), near)
        assert not _moved(alone, over)[20:44, 40:80].any()
        assert _moved(alone, over)[20:44, 8:24].all()

    def test_a_wash_is_the_nearest_pigment_glazed_at_its_transparency(self):
        """The picture of one fill is that pigment's wash glazed on the seed's paper."""
        shape = _box(20, 10, 70, 50, PIGMENTS["relief"])
        sheet = Sheet(w=W, h=H, gran_px=6.0, seed=4)
        style = PaperStyle(km_glazing=True)
        paper = paper_plate(sheet, Canvas.pixels(w=W, h=H), style)
        density = wash(shape.mask(w=W, h=H), sheet, body=0.85, pool=0.35)
        layer = (density, rgb(PIGMENTS["relief"]), TRANSPARENCY["relief"])
        expected = composite([layer], paper, style)
        assert np.allclose(_paint(shape, seed=4), expected, atol=1e-6)

    def test_each_wash_has_the_bits_of_one_laid_over_the_whole_sheet(self):
        """Small fills on a large plate, one cut by another, are the full-sheet washes exactly."""
        w, h = 300, 240
        far, near = _box(60, 70, 150, 120, "#26337a"), _box(110, 90, 190, 170, "#d9c178")
        sheet, style = Sheet(w=w, h=h, gran_px=6.0, seed=4), PaperStyle(km_glazing=True)
        paper = paper_plate(sheet, Canvas.pixels(w=w, h=h), style)
        front = near.mask(w=w, h=h)
        covers = [np.clip(far.mask(w=w, h=h) - front, 0, 1), front]
        layers: list[PigmentLayer] = []
        for shape, cover in zip((far, near), covers, strict=True):
            assert shape.fill is not None
            found = PIGMENT_REGISTRY.nearest(shape.fill)
            assert found.transparency is not None
            density = wash(cover, sheet, body=0.85, pool=0.35)
            layers.append((density, rgb(found.colour), found.transparency))
        painted = paint_drawing([far, near], w=w, h=h, seed=4)
        assert np.array_equal(painted, composite(layers, paper, style))


class TestWhatElseADrawingSays:
    """Opacities, gradients and dashes are painted as the drawing has them."""

    def test_a_translucent_fill_is_a_paler_wash_over_what_is_behind(self):
        """At a fifth of its opacity it is a good deal paler, and the far box shows through."""
        paper = _paint()
        near = _box(30, 10, 90, 54, "#26337a")
        glaze = dataclasses.replace(near, fill_opacity=0.2)
        dark, pale = (np.abs(paper - _paint(one))[20:44, 40:80].mean() for one in (near, glaze))
        assert 0 < 3 * pale < dark
        far = _box(4, 10, 60, 54, "#a03020")
        assert _moved(_paint(glaze), _paint(far, glaze))[20:44, 36:54].all()

    def test_a_gradient_is_a_wash_that_fades(self):
        """From blue to white, the left is blue and the right is nearly paper."""
        stops = ((0.0, Colour("#26337a"), 1.0), (1.0, Colour("#ffffff"), 1.0))
        run = Gradient(stops=stops, to_unit=(1 / 60, 0, 0, 1, -0.5, 0))
        box = dataclasses.replace(_box(30, 10, 90, 54, "#8f97b8"), gradient=run)
        marked = np.abs(_paint() - _paint(box)).mean(axis=-1)
        assert marked[20:44, 34:44].mean() > 3 * marked[20:44, 76:84].mean()

    def test_a_dashed_line_is_dashed_and_a_dotted_one_shows(self):
        """Dots under a brush's shortest stroke are laid all the same, one for each."""
        for dashes, cap, marks in (((14.0, 12.0), "butt", 3), ((0.0, 16.0), "round", 5)):
            line = dataclasses.replace(_line((), 3.0), dashes=dashes, cap=cap, dash_start=-4.0)
            on = _moved(_paint(), _paint(line))[28:37].any(axis=0).astype(int)
            assert np.count_nonzero(np.diff(on) == 1) == marks
        pale = dataclasses.replace(_line(), stroke_opacity=0.3)
        solid, faint = (np.abs(_paint() - _paint(one)).sum() for one in (_line(), pale))
        assert 0 < 2 * faint < solid


class TestInks:
    """A stroke is stamped in its class's brush, over every wash."""

    def test_every_line_of_a_shape_is_inked(self):
        """A shape of two lines darkens the paper along both."""
        painted = _moved(_paint(), _paint(_line((), 6.0, 16.0, 48.0)))
        assert painted[16, 20:76].all() and painted[48, 20:76].all()
        assert not painted[32].any()

    def test_a_shape_without_one_does_not_stop_the_rest(self):
        """Fills on both sides of a stroke are washed, and strokes on both sides of a fill inked."""
        left, right = _box(4, 8, 30, 56, "#26337a"), _box(60, 8, 90, 56, "#26337a")
        washed = _moved(_paint(), _paint(left, _line(), right))
        assert washed[12, 16] and washed[12, 75]
        high, low = _line((), 6.0, 10.0), _line((), 6.0, 54.0)
        inked = _moved(_paint(), _paint(high, _box(40, 28, 50, 36, "#26337a"), low))
        assert inked[10, 20] and inked[54, 20]

    def test_a_wider_stroke_is_a_wider_mark(self):
        """The brush takes its width from the stroke, about its nominal width across."""
        thin, thick = (
            int(_moved(_paint(), _paint(_line(width=width)))[:, 48].sum()) for width in (4.0, 16.0)
        )
        assert thin < 11
        assert 12 < thick < 26

    def test_a_stroke_lies_over_a_wash_in_front_of_it_in_the_file(self):
        """Ink is laid after every wash, so a later fill does not cover it."""
        fill = _box(4, 8, 92, 56, "#d9c178")
        assert _paint(_line(), fill)[32, 48].sum() < _paint(fill)[32, 48].sum() - 0.5

    def test_the_brush_is_the_first_class_named(self):
        """Classes the table does not name are passed over, and the first it does name is used."""
        brushes = {"beck": "TRK7-a", "track": "MAJ1-a"}
        beck = _paint(_line(("beck",)), brushes=brushes)
        assert (_paint(_line(("far", "beck", "track")), brushes=brushes) == beck).all()
        assert _moved(beck, _paint(_line(("track",)), brushes=brushes)).any()

    def test_any_other_stroke_takes_the_pen(self):
        """The default pen is MAJ6-e, and another pen is another mark."""
        plain = _paint(_line(("beck",)))
        assert (_paint(_line(), pen="MAJ6-e") == plain).all()
        assert _moved(plain, _paint(_line(), pen="TRK7-a")).any()


class TestTheCanvas:
    """The size and the seed are the caller's."""

    def test_the_picture_is_the_canvas_and_the_seed_its_paper(self):
        """No shapes is bare paper, h by w, and the default seed is 0."""
        paper = _paint()
        assert paper.shape == (H, W, 3)
        assert (paper == _paint(seed=0)).all()
        assert (paper != _paint(seed=1)).any()

    def test_the_seed_reaches_the_bristles(self):
        """On one paper, two seeds would still ink a dry brush differently."""
        dry = {"pen": "TRK7-a"}
        marks = [_paint(_line(), seed=s, **dry) - _paint(seed=s) for s in (0, 1)]
        assert np.abs(marks[0] - marks[1]).max() > 0.1

    @pytest.mark.parametrize(
        ("options", "message"),
        [
            ({"w": 0}, "a canvas is at least 1 by 1, got w=0, h=64"),
            ({"h": 0}, "a canvas is at least 1 by 1, got w=96, h=0"),
            ({"brushes": {"beck": "RIV9-a"}}, "no such brush 'RIV9-a'; did you mean RIV8-a?"),
            ({"pen": "biro"}, "no such brush 'biro'"),
        ],
        ids=["width", "height", "unused-class", "pen"],
    )
    def test_refusals(self, options, message):
        """A canvas with no room and a brush id that does not exist are refused, used or not."""
        asked: dict[str, Any] = {"w": W, "h": H, **options}
        with pytest.raises(ValueError) as raised:
            paint_drawing([], **asked)
        assert str(raised.value) == message
