"""Small sheets, masks and measurements for the tests of a wet wash.

Key functions: `sheet`, a small sheet of a kind; `block` and `spot`, a square and a disc to lay;
`dried_one`, a wash of one pigment let dry; `densities` and `density`, what a wash dries to; `inside` and `middle`, how far each pixel lies inside a
mask, and what lies well inside it.

Invariants: every plate is 300 pixels a side unless a test says otherwise, which one wash paints in
about a second.
"""

import numpy as np

from pyntpot.ink import Sheet, WetWash, edge_distance

SIDE = 300
F32 = np.float32


def sheet(kind: str = "cold", *, side: int = SIDE, scale: float = 1.0) -> Sheet:
    """A small sheet of a kind."""
    return Sheet(w=side, h=side, gran_px=4, seed=3, kind=kind, scale=scale)


def block(margin: int = 40, *, side: int = SIDE) -> np.ndarray:
    """A square, `margin` pixels in from the sheet's edges."""
    mask = np.zeros((side, side), F32)
    mask[margin : side - margin, margin : side - margin] = 1
    return mask


def spot(radius: float, *, at: tuple[float, float] | None = None, side: int = SIDE) -> np.ndarray:
    """A disc about a place, the middle of the sheet unless told."""
    x, y = at or (side / 2, side / 2)
    rows, columns = np.mgrid[:side, :side]
    return np.clip(radius - np.hypot(columns + 0.5 - x, rows + 0.5 - y) + 0.5, 0, 1).astype(F32)


def dried_one(name: str, kind: str = "cold", *, amount: float = 0.35) -> np.ndarray:
    """The density of one flat wash on a square, let dry."""
    wash = WetWash(sheet(kind))
    wash.fill(block(), {name: amount})
    return density(wash)


def densities(wash: WetWash) -> list[np.ndarray]:
    """The density of each pigment of a wash, let dry, in the order they were first laid."""
    return [np.asarray(layer[0], F32) for layer in wash.dry()]


def density(wash: WetWash) -> np.ndarray:
    """The density of the only pigment of a wash, let dry."""
    (plate,) = densities(wash)
    return plate


def inside(mask: np.ndarray) -> np.ndarray:
    """How far each pixel lies inside a mask."""
    return edge_distance(mask)


def middle(mask: np.ndarray, *, deep: float = 30) -> np.ndarray:
    """The pixels well inside a mask."""
    return inside(mask) > deep
