"""How strongly a part is coloured: as thinly as its own colour is, and by how much the next may differ."""

import dataclasses

import numpy as np
import pytest

from pyntpot.ink import Colour, Handling, Shape, Sheet, pigment
from pyntpot.ink.colour_thinning import as_thin_wash

from support.recipes import H, W, box, flat_fill, laid, levels, line


@pytest.mark.parametrize(
    ("colour", "name", "strength"),
    [
        ("#b8215e", "quinacridone_rose", 1.0),
        ("#dc90af", "quinacridone_rose", 0.5),
        ("#f3c3d0", "quinacridone_rose", 0.27),
        ("#a7b2df", "ultramarine", 0.4),
        ("#ecdfbe", "sand", 1.0),
        ("#000000", "indigo", 1.0),
    ],
    ids=["itself", "half", "pale pink", "pale blue", "a pale pigment", "darker than any"],
)
def test_a_pale_colour_is_a_pigment_laid_thin(colour: str, name: str, strength: float) -> None:
    """The pigment that comes nearest once it is thinned, never stronger than whole."""
    found, thin = as_thin_wash(Colour(colour))
    assert (found, thin) == (name, pytest.approx(strength, abs=0.03))
    assert thin <= 1


def test_white_is_bare_paper() -> None:
    """A white shape lays nothing, and hides what is behind it all the same."""
    sheet = Sheet(w=W, h=H, gran_px=6.0, seed=0)
    back = box(10, 10, 140, 100, fill=Colour("#b8215e"))
    front = box(50, 30, 100, 80, fill=Colour("#ffffff"))
    densities = laid([back, front], {}, sheet)
    assert list(densities) == [levels("quinacridone_rose")]
    rose = densities[levels("quinacridone_rose")]
    assert rose[40:70, 60:90].max() == 0 < rose[40:70, 20:40].min()


def test_a_thin_colour_is_laid_as_thin_as_it_is() -> None:
    """Pink is the rose at its share of the strength, whatever `body` says on top."""
    sheet = Sheet(w=W, h=H, gran_px=6.0, seed=0)
    rose, pink = (
        laid([box(20, 20, 130, 90, fill=Colour(colour))], {}, sheet)[levels("quinacridone_rose")]
        for colour in (str(pigment("quinacridone_rose").colour), "#dc90af")
    )
    middle = (slice(40, 70), slice(40, 110))
    assert pink[middle].mean() / rose[middle].mean() == pytest.approx(0.5, abs=0.03)


def test_a_pale_line_is_pale_until_its_ink_is_named() -> None:
    """A stroke's own colour is thinned as a fill's is, and a named ink is laid whole."""
    sheet = Sheet(w=W, h=H, gran_px=6.0, seed=0)
    pink = dataclasses.replace(line(50, 6.0), stroke=Colour("#dc90af"))
    rose = levels("quinacridone_rose")
    own = laid([pink], {}, sheet)[rose]
    named = laid([pink], {"*": Handling(ink="quinacridone_rose")}, sheet)[rose]
    assert own.sum() / named.sum() == pytest.approx(0.5, abs=0.01)


def test_no_two_parts_need_be_of_one_strength() -> None:
    """Each box is stronger or weaker by itself, in each pigment, and what it is told on average."""
    sheet = Sheet(w=W, h=H, gran_px=6.0, seed=0)
    boxes = [box(x, y, x + 8, y + 8) for x in range(5, 140, 14) for y in range(5, 100, 14)]
    mix = {"indigo": 0.5, "raw_sienna": 0.25}
    even = Handling(pigment=mix, body=1.0, fill=flat_fill)
    uneven = dataclasses.replace(even, body_varies=0.2)

    def middles(how: Handling, shapes: list[Shape], name: str) -> np.ndarray:
        density = laid(shapes, {"*": how}, sheet)[levels(name)]
        return np.array(
            [density[int(y) + 4, int(x) + 4] for (x, y) in (s.lines[0][0] for s in shapes)]
        )

    assert set(middles(even, boxes, "indigo")) == {0.5}
    blue, brown = (middles(uneven, boxes, name) for name in mix)
    assert np.exp(np.log(blue).mean()) == pytest.approx(0.5, rel=0.06)
    assert np.log(blue).std() == pytest.approx(0.2, abs=0.04)
    assert np.abs(np.log(blue / 0.5)).max() <= 2.2 * 0.2 + 1e-6
    assert abs(np.corrcoef(blue, brown)[0, 1]) < 0.4
    assert np.array_equal(middles(uneven, boxes[3:], "indigo"), blue[3:])
    strong = dataclasses.replace(uneven, pigment="indigo")
    assert middles(strong, boxes, "indigo").max() == 1
