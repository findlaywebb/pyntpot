"""What a drawing's shapes carry: paint, names and masks, and what is passed over."""

import dataclasses

import numpy as np
import pytest

from pyntpot.ink import Colour, Shape, read_svg

from support import REPO_ROOT
from support.svg import ROOT, drawing, read_body, read_text

SQUARE = 'd="M 0 0 h 10 v 10 h -10 z"'


def painted(tmp_path, attributes, around="{}"):
    """The fill, stroke and stroke width of a square with `attributes`."""
    (shape,) = read_body(tmp_path, around.format(f"<path {SQUARE} {attributes}/>"))
    return shape.fill, shape.stroke, shape.stroke_width


class TestPaint:
    """Fill and stroke follow SVG's defaults, inheritance and precedence."""

    @pytest.mark.parametrize(
        ("attributes", "paint"),
        [
            ("", ("#000000", None, 0)),
            ('fill="#A8C286"', ("#a8c286", None, 0)),
            ('fill="none" stroke="navy"', (None, "#000080", 1)),
            ('stroke="#fff" stroke-width="2.5px"', ("#000000", "#ffffff", 2.5)),
            ('stroke="red" stroke-width="0"', ("#000000", None, 0)),
            ('fill="red" style="fill: Blue ; stroke:#123"', ("#0000ff", "#112233", 1)),
            ('fill="red" style=" ; font-size:3em;"', ("#ff0000", None, 0)),
            ('style="FILL:red;fill:lime"', ("#00ff00", None, 0)),
            ('fill="transparent" stroke="red"', (None, "#ff0000", 1)),
            ('fill="currentColor" color="teal"', ("#008080", None, 0)),
            ('fill="rgb(10, 20, 300)"', ("#0a14ff", None, 0)),
            ('fill="hsl(120, 100%, 50%)"', ("#00ff00", None, 0)),
            ('fill="#a8c286ff" opacity="1" fill-opacity="100%"', ("#a8c286", None, 0)),
            ('fill="none" fill-opacity="0.5" stroke="red"', (None, "#ff0000", 1)),
            ('stroke-dasharray="4 2"', ("#000000", None, 0)),
            (
                'stroke="red" stroke-linecap="round" stroke-dasharray="none"',
                ("#000000", "#ff0000", 1),
            ),
        ],
    )
    def test_the_paint_of_one_shape(self, tmp_path, attributes, paint):
        """Each set of attributes comes to its pinned fill, stroke and width."""
        assert painted(tmp_path, attributes) == paint

    @pytest.mark.parametrize(
        ("attributes", "paint"),
        [
            ("", ("#ff0000", "#0000ff", 3)),
            ('fill="lime"', ("#00ff00", "#0000ff", 3)),
            ('stroke="inherit" style="fill:inherit"', ("#ff0000", "#0000ff", 3)),
        ],
        ids=["all", "one replaced", "inherit"],
    )
    def test_a_group_hands_its_paint_down(self, tmp_path, attributes, paint):
        """A shape takes what it does not set from the groups around it."""
        around = '<g fill="red"><g style="stroke:blue" stroke-width="3">{}</g></g>'
        assert painted(tmp_path, attributes, around) == paint

    def test_the_root_hands_its_paint_down(self, tmp_path):
        """Paint set on the svg element reaches a shape, and a group's ends with the group."""
        body = f'<g fill="red"><path {SQUARE}/></g><path {SQUARE}/>'
        shapes = read_text(tmp_path, drawing(body, f'{ROOT} fill="lime"'))
        assert [s.fill for s in shapes] == ["#ff0000", "#00ff00"]

    def test_a_colour_is_the_engines_own(self, tmp_path):
        """A fill is a `Colour`, so it carries its channels."""
        fill, _, _ = painted(tmp_path, 'fill="#102030"')
        assert isinstance(fill, Colour)
        assert fill.rgb8 == (16, 32, 48)


class TestLeftOut:
    """What paints nothing is passed over, its contents unread."""

    @pytest.mark.parametrize(
        "body",
        [
            "<path {} fill='none'/>",
            "<path {} display='none' filter='url(#a)'/>",
            "<path {} visibility='hidden'/>",
            "<path {} visibility='collapse'/>",
            "<g style='display:none'><text>x</text><path {}/></g>",
            "<g visibility='hidden'><path {}/></g>",
            "<defs><linearGradient/><path {}/><use/></defs>",
            "<symbol><path {}/></symbol>",
            "<clipPath><path {}/></clipPath>",
            "<title>A tarn</title><desc>By a fell</desc><metadata><path {}/></metadata>",
            "<e:view xmlns:e='urn:editor'><path {}/></e:view>",
            "<line x2='5' y2='5'/>",
        ],
    )
    def test_nothing_is_drawn(self, tmp_path, body):
        """A drawing of only this has no shapes."""
        assert read_body(tmp_path, body.format(SQUARE)) == []

    def test_a_hidden_drawing_has_no_shapes(self, tmp_path):
        """An svg element that is not displayed draws nothing."""
        text = drawing(f"<path {SQUARE}/>", f'{ROOT} display="none"')
        assert read_text(tmp_path, text) == []

    def test_a_visible_child_of_a_hidden_group_is_drawn(self, tmp_path):
        """Visibility can be turned back on inside a group."""
        body = f'<g visibility="hidden"><path {SQUARE} visibility="visible"/></g>'
        assert len(read_body(tmp_path, body)) == 1

    def test_what_follows_a_passed_over_element_is_read(self, tmp_path):
        """A definition ends where it closes; the shape after it is drawn."""
        body = f'<defs><g><path {SQUARE}/></g></defs><path id="after" {SQUARE}/>'
        assert [s.name for s in read_body(tmp_path, body)] == ["after"]

    def test_a_shape_may_hold_its_title(self, tmp_path):
        """A title inside a shape is passed over and the shape is drawn."""
        assert len(read_body(tmp_path, f"<path {SQUARE}><title>Wall</title></path>")) == 1

    def test_an_editors_own_attributes_are_ignored(self, tmp_path):
        """An attribute of another namespace changes nothing."""
        body = f'<path xmlns:e="urn:editor" e:opacity="0.5" e:fill="red" {SQUARE}/>'
        assert read_body(tmp_path, body)[0].fill == "#000000"


class TestNames:
    """A shape carries the names its element has."""

    def test_the_id_and_the_classes(self, tmp_path):
        """The id is the name and the class attribute is split into its names, in order."""
        (shape,) = read_body(tmp_path, f'<path id="beck" class="wet  far" {SQUARE}/>')
        assert (shape.name, shape.classes) == ("beck", ("wet", "far"))

    def test_an_unnamed_shape(self, tmp_path):
        """Without either, the name is empty and there are no classes."""
        (shape,) = read_body(tmp_path, f"<path {SQUARE}/>")
        assert (shape.name, shape.classes) == ("", ())

    def test_a_shape_is_frozen_and_built_by_keyword(self):
        """A shape needs only its lines, by name, and refuses assignment."""
        shape = Shape(lines=[[(0, 0), (1, 1)]])
        assert dataclasses.astuple(shape)[1:] == (None, None, 0.0, False, "", ())
        with pytest.raises(dataclasses.FrozenInstanceError):
            shape.name = "tarn"  # ty: ignore[invalid-assignment]


class TestMask:
    """A shape's mask is its inside, on the canvas it was read for."""

    def test_a_rectangle_covers_its_own_pixels(self, tmp_path):
        """The mask is (h, w), y runs down, and a half-covered row is half."""
        (shape,) = read_body(tmp_path, '<rect x="2" y="1" width="3" height="1.5"/>')
        mask = shape.mask(w=6, h=4)
        assert mask.dtype == np.float32
        assert mask.tolist() == [
            [0, 0, 0, 0, 0, 0],
            [0, 0, 1, 1, 1, 0],
            [0, 0, 0.5, 0.5, 0.5, 0],
            [0, 0, 0, 0, 0, 0],
        ]

    def test_an_open_line_fills_as_if_closed(self, tmp_path):
        """A path without Z has the inside it would have with one."""
        body = '<path d="M 1 1 H 5 V 5 H 1"/><path d="M 1 1 H 5 V 5 H 1 Z"/>'
        is_open, closed = read_body(tmp_path, body)
        assert np.array_equal(is_open.mask(w=6, h=6), closed.mask(w=6, h=6))
        assert is_open.mask(w=6, h=6).sum() == 16

    @pytest.mark.parametrize(
        ("attributes", "middle"),
        [("", 1), ('fill-rule="nonzero"', 1), ('style="fill-rule:evenodd"', 0)],
        ids=["default", "nonzero", "evenodd"],
    )
    def test_the_fill_rule_decides_a_hole(self, tmp_path, attributes, middle):
        """Two squares wound alike are one under nonzero, and a ring under evenodd."""
        d = "M 0 0 h 9 v 9 h -9 z M 3 3 h 3 v 3 h -3 z"
        (shape,) = read_body(tmp_path, f'<path {attributes} d="{d}"/>')
        mask = shape.mask(w=9, h=9)
        assert mask[4, 4] == middle
        assert mask[1, 1] == 1
        assert shape.evenodd is (middle == 0)

    def test_a_mask_with_no_size_is_refused(self):
        """A mask is at least one pixel each way."""
        with pytest.raises(ValueError, match="at least 1 by 1"):
            Shape(lines=[[(0, 0), (1, 1)]]).mask(w=0, h=4)


class TestTheFellDrawing:
    """The repository's own drawing reads whole."""

    def test_its_shapes_come_back_in_order(self):
        """All 17 paths are read: eight washes, then nine strokes with their pens."""
        path = REPO_ROOT / "examples" / "drawings" / "fell.svg"
        shapes = read_svg(path, w=600, h=400)
        assert [s.name for s in shapes[:4]] == ["sun", "far-fell", "main-fell", "tarn"]
        assert [s.stroke is None for s in shapes] == [True] * 8 + [False] * 9
        assert [s.classes for s in shapes[8:13]] == [
            ("pen",),
            ("pen",),
            ("pen",),
            ("track",),
            ("beck",),
        ]
        assert len(shapes[10].lines) == 28
        assert (shapes[3].fill, shapes[12].stroke_width) == ("#9ec4de", 2)
