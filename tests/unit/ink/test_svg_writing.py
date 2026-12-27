"""What `write_svg` puts in a file, and what `read_svg` gets back from it."""

import math
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest

from pyntpot.ink import Colour, Gradient, Group, Shape, read_svg, select, write_svg

W, H = 200, 150
BLUE, BLACK = Colour("#336699"), Colour("#000000")
RING = [(10.0, 10.0), (60.0, 12.0), (40.0, 70.0), (10.0, 10.0)]
SOLID = Shape(lines=[RING], fill=BLACK)
STOPS = (
    (0.0, Colour("#ff0000"), 1.0),
    (0.5, Colour("#00ff00"), 0.25),
    (1.0, Colour("#0000ff"), 1.0),
)
ALONG = Gradient(stops=STOPS, to_unit=(0.02, 0.001, 0.004, 0.03, -0.3, 0.2))
AROUND = Gradient(stops=STOPS, to_unit=(0.02, 0.001, 0.004, 0.03, -0.8, -0.9), radial=True)
NO_LENGTH = Gradient(stops=STOPS, to_unit=(0, 1, 0, 1, 0, 0))
NO_AREA = Gradient(stops=STOPS, to_unit=(1, 1, 1, 1, 0, 0), radial=True)


def there_and_back(directory: Path, *shapes: Shape) -> list[Shape]:
    """The shapes written to a file and read from it."""
    path = directory / "written.svg"
    write_svg(shapes, path, w=W, h=H)
    return read_svg(path, w=W, h=H)


def said(shape: Shape) -> tuple[Shape, list[tuple[str, tuple[str, ...]]]]:
    """What a shape says of itself: all but its points and the numbers of its groups."""
    groups = [(one.name, one.classes) for one in shape.groups]
    return replace(shape, lines=[], groups=()), groups


class TestRoundTrip:
    """A drawing comes back as it was."""

    @pytest.mark.parametrize(
        "shape",
        [
            Shape(lines=[RING], fill=BLUE),
            Shape(lines=[RING, RING[::-1]], fill=BLUE, fill_opacity=0.35, evenodd=True),
            Shape(lines=[RING[:3]], stroke=BLUE, stroke_width=2.25, stroke_opacity=0.5),
            Shape(
                lines=[RING[:2]],
                stroke=BLUE,
                stroke_width=3.0,
                dashes=(4.5, 2.0, 0.0, 1.0),
                dash_start=-1.5,
                cap="round",
            ),
            Shape(lines=[RING], fill=BLUE, name='a "b" <c> & d\'', classes=("x&y", '"', "<")),
            Shape(
                lines=[RING],
                fill=BLUE,
                groups=(Group(name="tree"), Group(classes=("bough", "old"), number=3)),
            ),
        ],
        ids=["fill", "evenodd", "stroke", "dashes", "names", "groups"],
    )
    def test_what_a_shape_says(self, tmp_path: Path, shape: Shape) -> None:
        """Every field, whatever characters its names hold, and its points to 0.05 pixels."""
        (back,) = there_and_back(tmp_path, shape)
        assert said(back) == said(shape)
        assert [len(line) for line in back.lines] == [len(line) for line in shape.lines]
        for one, other in zip(back.lines, shape.lines, strict=True):
            assert np.abs(np.array(one) - np.array(other)).max() < 0.05

    @pytest.mark.parametrize("run", [ALONG, AROUND], ids=["linear", "radial"])
    def test_a_gradient(self, tmp_path: Path, run: Gradient) -> None:
        """Its shares are the same at every pixel, and its fill is the mean of its colours."""
        shape = Shape(lines=[RING], fill=run.middle, gradient=run)
        (back,) = there_and_back(tmp_path, shape)
        assert back.fill == run.middle
        assert back.gradient is not None
        assert back.gradient.stops == STOPS
        pairs = zip(back.gradient.shares(w=W, h=H), run.shares(w=W, h=H), strict=True)
        for (_, share), (_, was) in pairs:
            assert np.abs(share - was).max() < 1e-4

    def test_things_are_still_things(self, tmp_path: Path) -> None:
        """Two leaves of two shapes, on one twig, are picked as two leaves and one twig."""
        twig = Group(name="twig")
        shapes = [
            Shape(
                lines=[[(x + 20.0 * leaf, y) for x, y in RING[: 4 - rib]]],
                stroke=BLACK,
                stroke_width=1.0,
                groups=(twig, Group(classes=("leaf",), number=leaf)),
            )
            for leaf in (1, 2)
            for rib in (0, 1)
        ]
        back = there_and_back(tmp_path, *shapes)
        assert [len(thing) for thing in select(back, ".leaf")] == [2, 2]
        assert [len(thing) for thing in select(back, "#twig")] == [4]

    def test_an_id_is_written_once(self, tmp_path: Path) -> None:
        """A name used again is numbered, past any name that is taken; one gradient is written once."""
        names = ["leaf", "leaf", "leaf-2", "leaf", "gradient-1"]
        shapes = [Shape(lines=[RING], fill=ALONG.middle, name=n, gradient=ALONG) for n in names]
        back = there_and_back(tmp_path, *shapes)
        assert [one.name for one in back] == ["leaf", "leaf-3", "leaf-2", "leaf-4", "gradient-1"]
        text = (tmp_path / "written.svg").read_text(encoding="utf-8")
        assert text.count("<linearGradient") == text.count('id="gradient-2"') == 1

    def test_points_that_say_nothing_are_left_out(self, tmp_path: Path) -> None:
        """A straight line of a hundred points is written with two."""
        straight = [(float(x), 5.0) for x in range(100)]
        (back,) = there_and_back(tmp_path, Shape(lines=[straight], stroke=BLACK, stroke_width=1.0))
        assert back.lines == [[(0, 5), (99, 5)]]

    def test_a_shape_with_no_colour_is_for_an_editor(self, tmp_path: Path) -> None:
        """It is in the file, with no paint, and is not read back."""
        assert there_and_back(tmp_path, Shape(lines=[RING], name="ghost")) == []
        assert 'id="ghost" fill="none"' in (tmp_path / "written.svg").read_text(encoding="utf-8")

    def test_no_shapes_is_a_bare_canvas(self, tmp_path: Path) -> None:
        """An empty drawing is a drawing."""
        assert there_and_back(tmp_path) == []


class TestRefused:
    """What cannot be written is refused before a file is made."""

    @pytest.mark.parametrize(
        ("shape", "found"),
        [
            (replace(SOLID, name="a\x00b"), "which XML cannot"),
            (replace(SOLID, classes=("a\ufffe",)), "which XML cannot"),
            (replace(SOLID, classes=("two words",)), "a class is one word, got 'two words'"),
            (replace(SOLID, classes=("",)), "a class is one word, got ''"),
            (replace(SOLID, groups=(Group(classes=("a b",)),)), "a class is one word"),
            (replace(SOLID, lines=[[(0.0, math.nan), (1.0, 1.0)]]), "a point that is not finite"),
            (replace(SOLID, stroke=BLACK, stroke_width=math.inf), "a number that is not finite"),
            (replace(SOLID, gradient=NO_LENGTH), "a gradient with no length"),
            (replace(SOLID, gradient=NO_AREA), "a gradient with no length"),
        ],
        ids=[
            "zero byte",
            "no character",
            "words",
            "no word",
            "group",
            "point",
            "width",
            "linear",
            "radial",
        ],
    )
    def test_a_shape_a_file_cannot_hold(self, tmp_path: Path, shape: Shape, found: str) -> None:
        """The message says which, and nothing is left on disk."""
        path = tmp_path / "written.svg"
        with pytest.raises(ValueError, match=found):
            write_svg([shape], path, w=W, h=H)
        assert not path.exists()

    @pytest.mark.parametrize(
        ("w", "h", "tolerance", "found"),
        [
            (0, H, 0.1, "at least 1 by 1"),
            (W, 0, 0.1, "at least 1 by 1"),
            (W, H, -1.0, "the tolerance is"),
            (W, H, math.inf, "the tolerance is"),
        ],
        ids=["no width", "no height", "under 0", "endless"],
    )
    def test_a_canvas_or_a_tolerance_that_means_nothing(
        self, tmp_path: Path, w: int, h: int, tolerance: float, found: str
    ) -> None:
        """Each is refused by name."""
        with pytest.raises(ValueError, match=found):
            write_svg([], tmp_path / "written.svg", w=w, h=h, tolerance=tolerance)
