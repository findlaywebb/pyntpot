"""Small shapes painted by a recipe on a small sheet, and the densities that come of it.

A density is found by the colour of its pigment in whole levels, which `levels` gives for a name.
"""

from collections.abc import Mapping, Sequence

import numpy as np

from pyntpot.ink import Colour, Handling, Recipe, Selector, Shape, Sheet, drawing_layers, pigment

#: The sheet the shapes are for, in pixels, and the two colours they come in.
W, H = 150, 110
GREEN, RED = Colour("#4f7d36"), Colour("#a03020")
Parts = Mapping[Selector, Handling]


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


def _whole(rgb: np.ndarray | Sequence[float]) -> tuple[int, int, int]:
    """A colour in whole levels."""
    red, green, blue = (round(float(channel) * 255) for channel in rgb)
    return red, green, blue


def flat_fill(
    cover: np.ndarray, mix: Mapping[str, np.ndarray], sheet: Sheet, seed: int
) -> dict[str, np.ndarray]:
    """A fill with no edge of its own."""
    del sheet, seed
    return {name: cover * body for name, body in mix.items()}
