"""What turns a flat part of a drawing into a round one, for the plates painted from drawings of our own.

`as_one_wash` makes a recipe's fill of what lays one pigment; `crescent` is the side of a part that faces one way, as wide as the part is thick; `with_lines` picks the shapes a pass needs, so
that it does not redraw every line of the drawing; `weakened` changes a layer's strength, or lays it as body colour.

It is a helper, not a picture.
"""

from collections.abc import Callable, Mapping, Sequence

import numpy as np

from pyntpot.ink import PigmentLayer, Shape, Sheet, blurred, edge_distance

#: A pixel is a part's own where it covers more than this of it.
HALF = 0.5
#: A layer that says nothing of how much it hides is a density and a colour.
_PLAIN = 2
#: The thickest a part is taken to be, in full-size pixels: its shade is no wider than suits that.
_THICK = 60


type OneLaid = Callable[[np.ndarray, np.ndarray, Sheet, int], np.ndarray]
type AllLaid = Callable[
    [np.ndarray, Mapping[str, np.ndarray], Sheet, int], Mapping[str, np.ndarray]
]


def as_one_wash(lay: OneLaid) -> AllLaid:
    """A fill for a recipe from what lays one pigment: a mixture is one wash, so every pigment in it takes the same edge and dots."""

    def fill(
        cover: np.ndarray, strengths: Mapping[str, np.ndarray], sheet: Sheet, seed: int
    ) -> Mapping[str, np.ndarray]:
        return {name: lay(cover, strength, sheet, seed) for name, strength in strengths.items()}

    return fill


def has_edge(cover: np.ndarray) -> bool:
    """Whether a part shows at all, and has an edge to measure from."""
    return bool(cover.max() > HALF > cover.min())


def crescent(cover: np.ndarray, toward: tuple[int, int], sheet: Sheet) -> np.ndarray:
    """The side of a part that lies one way: 1 at its edge there and 0 across the rest.

    `toward` is the way across and down: (1, 1) is its top left side, and (-1, -1) its bottom right.
    """
    thick = float(edge_distance(cover).max()) if has_edge(cover) else 1.0
    deep = float(np.clip(thick, 1, _THICK * sheet.scale))
    off = max(round(deep * 0.55), 1)
    moved = np.roll(cover, (off * toward[1], off * toward[0]), (0, 1))
    return blurred(np.clip(cover - moved, 0, 1), deep * 0.32) * cover


def with_lines(shapes: Sequence[Shape], kinds: Sequence[str]) -> list[Shape]:
    """What is filled, which hides what is behind it, and of the open lines only those of some classes."""
    return [shape for shape in shapes if shape.fill is not None or set(kinds) & set(shape.classes)]


def weakened(
    layer: PigmentLayer, strength: np.ndarray | float, covers: float | None = None
) -> PigmentLayer:
    """A layer at a share of its strength, and hiding that much of what is under it if `covers` is given."""
    laid = np.clip(np.asarray(layer[0]) * strength, 0, 1).astype(np.float32)
    if covers is not None:
        return laid, layer[1], covers
    return (laid, layer[1]) if len(layer) == _PLAIN else (laid, layer[1], layer[2])
