"""A wash that dried as it was laid: a crisp edge, a darker rim just inside it, and colour that drifts.

Key names: `lay_crisp`, a density for each pigment of a wash; `Drift`, what a sheet of paper does to every
wash on it, worked out once for them all; `narrow`, where a shape is too thin to have an inside.

Wet paint on dry paper stops where the brush did. Its edge is sharp, wanders a pixel or two with the
hand and the tooth, and is where the pigment is carried as it dries. `wash` has the softer edge of
paint laid on damp paper; `soften` here is the same softening, for a sheet that is told it is damp.

It mixes no pigments and decides no strength.

Invariants: on a dry sheet no pixel further than the wander outside the cover takes any paint; the
drift is the sheet's, so a wash in a window is the wash the whole plate would have there.
"""

import dataclasses
from collections.abc import Mapping
from typing import Self

import numpy as np

from pyntpot.ink.keyed import keyed_rng
from pyntpot.ink.noise import F32, blur, chamfer_distance
from pyntpot.ink.sheet import Sheet
from pyntpot.ink.washing import soften
from pyntpot.ink.windowing import Window

#: The cells of the two fields a sheet has not got, in full-size pixels: the hand's and the water's.
_HAND_PX, _WATER_PX = 17.0, 46.0
#: How far the edge wanders on each field, end to end, in full-size pixels: slowly, by hand, on the tooth.
_WANDER_PX = (2.6, 1.6, 1.2)
#: A wash has room to wander where it is half as wide as this, in the same, and less where it is not.
_ROOM_PX = 4.0
#: The mean depth of the wash within that of its edge, over the depth itself, where it has room.
_ROOMY = 0.38
#: A pixel is inside where the cover is more than this.
_COVERED = 0.5
#: How many pixels from a pixel that lies well inside a shape the shape is not narrow.
_NEAR = 3
#: How wide the edge is from paint to none, in render pixels.
_EDGE_PX = 0.8
#: How fast the rim falls away inward, in full-size pixels: the dried line, and the pigment drawn to it.
_LINE_PX, _DRAWN_PX = 1.8, 11.0
#: How much of the pool is in the second.
_DRAWN = 0.3
#: How unevenly the rim lies: the least of it, and what the paper and the hand vary it by.
_RIM_LEAST, _RIM_VARIES = 0.35, 2.2
#: How much the strength drifts from place to place: by the water, by the damp and by the tooth.
_WATER, _DAMP, _TOOTH = 0.54, 0.48, 0.2
#: How far the pits' own spread is drawn out, so that `grain` is a share of the strength.
_PITS = 2.2


@dataclasses.dataclass(frozen=True)
class Drift:
    """How the paper and the water vary every wash on a sheet, `(h, w)` arrays.

    Attributes:
        wander: How far out the edge is carried, in full-size pixels.
        rim: How heavily the rim dries, about 1 on average.
        flow: What the strength is multiplied by.
        pits: How deep the paper is, about 0 on average.
    """

    wander: np.ndarray
    rim: np.ndarray
    flow: np.ndarray
    pits: np.ndarray

    @classmethod
    def of(cls, sheet: Sheet) -> Self:
        """The drift of a sheet, by its seed."""
        hand, water = (
            sheet.noise(cell, rng=keyed_rng(sheet.seed, "drift", round(cell))) - F32(0.5)
            for cell in (_HAND_PX, _WATER_PX)
        )
        slow, fine, damp = (field - F32(0.5) for field in (sheet.coarse, sheet.fine, sheet.wet))
        by = [F32(most) for most in _WANDER_PX]
        rim = F32(_RIM_LEAST) + np.clip(0.3 + slow, 0.0, 1.0) * (1 + hand) * F32(_RIM_VARIES)
        pits = sheet.pits(1.0)
        return cls(
            wander=by[0] * slow + by[1] * hand + by[2] * fine,
            rim=rim,
            flow=(1 + F32(_WATER) * water + F32(_DAMP) * damp) * (1 + F32(_TOOTH) * fine),
            pits=(pits - pits.mean()) * F32(_PITS),
        )

    def window(self, window: Window) -> "Drift":
        """The drift of a part of the plate."""
        return Drift(self.wander[window], self.rim[window], self.flow[window], self.pits[window])


def lay_crisp(
    cover: np.ndarray,
    strengths: Mapping[str, np.ndarray],
    sheet: Sheet,
    drift: Drift,
    *,
    more: tuple[float, float] = (0.0, 0.0),
    thin: np.ndarray | None = None,
) -> dict[str, np.ndarray]:
    """A wash of one pigment or several.

    Where the shape is too thin to have an inside, it has no edge to wander or dry darker either: the
    wash is laid by how much of each pixel is covered, so a stem on a proof is as heavy wherever it falls.

    Source: `edge-darkening` in docs/explanation/references.md.

    Args:
        cover: Where it goes, `(h, w)` in 0 to 1.
        strengths: How strong each pigment is laid at each pixel, 0 to 1.
        sheet: The paper, the size of the cover. At a `damp` of 0 the edge stays crisp.
        drift: What the paper does to it, the size of the cover.
        more: How much more pigment there is at the rim, as a share of the strength there, and how much
            more in the paper's hollows, on the same measure.
        thin: Where the shape is too thin, as `narrow` has it, for a cover that is only what shows of one. None is
            what `narrow` says of the cover.

    Returns:
        A density for each pigment, `(h, w)` in 0 to 1.
    """
    pool, grain = more
    inside = _inside(cover, sheet.scale, drift.wander)
    laid = np.clip(inside * F32(sheet.scale / _EDGE_PX) + F32(0.5), 0.0, 1.0)
    if thin is None:
        thin = narrow(cover)
    if thin.any():
        laid = np.where(thin, np.maximum(laid, cover), laid)
    depth = np.maximum(inside, 0.0)
    rim = np.exp(-depth / F32(_LINE_PX)) + F32(_DRAWN) * np.exp(-depth / F32(_DRAWN_PX))
    laid = laid * (drift.flow + F32(pool) * rim * drift.rim) * (1 + F32(grain) * drift.pits)
    return {name: soften(laid * strength, sheet) for name, strength in strengths.items()}


def narrow(cover: np.ndarray) -> np.ndarray:
    """Where a shape is too thin to have a pixel well inside it, and is not a wider one's edge or point.

    Args:
        cover: The shape, `(h, w)` in 0 to 1.

    Returns:
        `(h, w)` booleans, all of them false for a shape three pixels wide everywhere.
    """
    on = np.pad(cover > _COVERED, 1, mode="edge")
    deep = on[1:-1, 1:-1] & on[:-2, 1:-1] & on[2:, 1:-1] & on[1:-1, :-2] & on[1:-1, 2:]
    for _ in range(_NEAR):
        for plane in (deep, deep.T):
            before = plane.copy()
            plane[1:] |= before[:-1]
            plane[:-1] |= before[1:]
    return (cover > 0) & ~deep


def _inside(cover: np.ndarray, scale: float, wander: np.ndarray) -> np.ndarray:
    """How far inside the edge of a wash each pixel is, in full-size pixels; under 0 outside it."""
    on = cover > _COVERED
    if not on.any():
        return np.full(cover.shape, -np.inf, F32)
    within, without = chamfer_distance(~on), chamfer_distance(on)
    # Distances run from middle to middle, so the edge is half a pixel short of either.
    distance = _steps_smoothed(np.where(on, within - F32(0.5), F32(0.5) - without))
    room = blur(np.maximum(distance, 0.0), _ROOM_PX * scale) / F32(_ROOMY * _ROOM_PX * scale)
    return distance / F32(scale) + wander * np.minimum(room, 1.0)


def _steps_smoothed(field: np.ndarray) -> np.ndarray:
    """A field with each pixel averaged with its neighbours, half of it its own, along both axes.

    The narrowest `blur` is twice as wide, and would take a blade of grass with it.
    """
    for _ in range(2):
        padded = np.pad(field, ((1, 1), (0, 0)), mode="edge")
        field = ((padded[:-2] + 2 * padded[1:-1] + padded[2:]) / F32(4)).T
    return field
