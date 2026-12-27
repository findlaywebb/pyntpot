"""What a brush touches of the paper, and where it has been.

Key type: `Touched`, the full-size record of where a wash has been laid on a sheet: `under`, what a
wide brush pressed over an area touches of the paper; `mark`, a touch added to the record;
`edges`, how far each pixel lies from dry paper, or from an edge laid across a wash that had dried.

It holds no water and no pigment.

Invariants: every field is the full-size sheet's, `float32`; a mark reads and changes only its own
part of the sheet.
"""

import math

import numpy as np

from pyntpot.ink.keyed import keyed_rng
from pyntpot.ink.noise import F32, blur, chamfer_distance
from pyntpot.ink.paper_kinds import PaperKind, bumps
from pyntpot.ink.wet_film import Film

#: How far apart the places are where a loaded edge catches on the tooth, in teeth, and how far
#: from the middle of that field they start.
_CATCH_TEETH, _CATCH_FROM = 7.0, 0.55
#: How far a hand's own unsteadiness moves an edge, in full-size pixels.
_WANDER = 1.6
#: What a loaded brush touches of the paper, and a dry one.
_LOADED, _DRAGGED = 1.35, 0.30
#: How soft the edge of a touch is on the paper's height, and at the edge of the brush.
_BREAK, _EDGE = 4.5, 1.1
#: What of the height an edge follows where it runs free, and where it catches.
_FREE, _CAUGHT = 0.06, 0.9
#: How far a seam is looked for, in full-size pixels.
SEAM_PX = 24
#: The share of a pixel over which it is touched, and how wet a place is under which paint on it has
#: dried enough to keep an edge laid across it, water and damp together, and the damp that counts.
_HALF, _DRIED, _DAMP = 0.5, 0.3, 0.35
#: How little size a paper has for ink to creep in it, so that no edge stays where it was laid.
CREEPS = 0.2
#: How deep water stands to count as touching everywhere under it.
FULL_TOUCH = 8.0


class Touched:
    """Where a wash has touched a sheet, at full size.

    Attributes:
        free: How much of each pixel is not under masking fluid, 0 to 1, or `None` for all of it.
        share: How much of each pixel has been touched, 0 to 1.
        seam: How far each pixel lies from an edge laid across dry paint: over 0 on the side that was
            laid, under 0 on the other, and `SEAM_PX` where there is none near.
    """

    def __init__(self, height: np.ndarray, kind: PaperKind, seed: int) -> None:
        """A sheet nothing has touched, its height evenly spread."""
        self._height, self._kind = height, kind
        self.free: np.ndarray | None = None
        self._catch, self._hand = _hand_fields(height.shape, kind.tooth_px, seed)
        self.clear()

    def clear(self) -> None:
        """Forget every touch."""
        self.share = np.zeros(self._height.shape, F32)
        self.seam = np.full(self._height.shape, F32(SEAM_PX))

    def under(self, cover: np.ndarray, dryness: float | np.ndarray) -> np.ndarray:
        """What a wide brush pressed over an area touches of the paper.

        A loaded brush floods the paper and its edge runs smooth, but for the places where it
        catches; a dry one touches the peaks alone.

        Args:
            cover: The area, 0 to 1, the full-size sheet's shape.
            dryness: 0 for a loaded brush to 1 for one dragged nearly dry.
        """
        tooth = self._kind.tooth_px
        near, far = blur(cover, 1.4), blur(cover, tooth * 0.45)
        edge = (near + (far - near) * self._catch - F32(0.5)) * F32(2)
        edge += self._hand * np.minimum(near, 1 - near) * 2
        bite = F32(_FREE) + F32(_CAUGHT - _FREE) * self._catch
        edge += (self._height - F32(0.5)) * bite
        touch = np.clip(edge * F32(_EDGE) * (2 - self._catch) + F32(0.5), 0, 1)
        touch *= cover > 0
        press = _LOADED + (_DRAGGED - _LOADED) * dryness
        return touch * np.clip((self._height - (1 - F32(1) * press)) * F32(_BREAK) + F32(0.5), 0, 1)

    def freed(self, field: np.ndarray, at: tuple[slice, slice]) -> np.ndarray:
        """A field over a part of the sheet, with nothing where the paper is masked."""
        return field if self.free is None else field * self.free[at]

    def mark(self, at: tuple[slice, slice], touch: np.ndarray, film: Film) -> None:
        """Add a touch to the record, and the edge it leaves across paint that had dried.

        On paper with no size there is no such edge: the ink creeps over it.

        Args:
            at: The part of the sheet it lies in, in whole cells.
            touch: How much of each pixel it touches.
            film: The water as it stood before the touch.
        """
        had = self.share[at]
        if had.any() and self._kind.sizing > CREEPS:
            cell = film.ground.cell
            rows, columns = (slice(part.start // cell, math.ceil(part.stop / cell)) for part in at)
            wet = (
                film.water[rows, columns] * 6 + np.maximum(film.damp[rows, columns] - _DAMP, 0) * 3
            )
            wet = np.repeat(np.repeat(wet, cell, 0), cell, 1)[: had.shape[0], : had.shape[1]]
            across = (had > _HALF) & (touch < _HALF) & (wet < _DRIED)
            if across.any():
                laid = touch > _HALF
                near = np.where(laid, chamfer_distance(across), -chamfer_distance(laid))
                seam = self.seam[at]
                np.copyto(seam, near, where=np.abs(near) < np.abs(seam))
        np.maximum(had, touch, out=had)

    def edges(self, wet: np.ndarray) -> np.ndarray:
        """How far each wet pixel lies from an edge, in pixels, up to `SEAM_PX`."""
        seam = np.where(self.seam > 0, self.seam, F32(SEAM_PX))
        return np.minimum(seam, chamfer_distance(wet < _HALF))


def _hand_fields(shape: tuple[int, ...], tooth: float, seed: int) -> tuple[np.ndarray, np.ndarray]:
    """Where an edge catches on the tooth, 0 to 1, and how far the hand moves it, slowly."""
    step = 6
    small = (shape[0] // step + 2, shape[1] // step + 2)
    slow = bumps(small, _CATCH_TEETH * tooth / step, keyed_rng(seed, "wet touch", "catch"))
    slower = bumps(small, 2.4 * _CATCH_TEETH * tooth / step, keyed_rng(seed, "wet touch", "slow"))
    catch = np.clip((0.75 * slow + 0.65 * slower - _CATCH_FROM) * 1.4, 0, 1)
    wander = bumps(small, 4.0 * tooth / step, keyed_rng(seed, "wet touch", "hand"))
    return _enlarged(catch, step, shape), _enlarged(wander, step, shape) * F32(0.18 * _WANDER)


def _enlarged(field: np.ndarray, step: int, shape: tuple[int, ...]) -> np.ndarray:
    """A coarse field carried up `step` times, smoothly, and cut to a shape."""
    h, w = shape
    rows = (np.arange(h, dtype=F32) + F32(0.5)) / step
    columns = (np.arange(w, dtype=F32) + F32(0.5)) / step
    y, x = rows.astype(np.int32), columns.astype(np.int32)
    down = field[y] + (field[y + 1] - field[y]) * (rows - y)[:, None]
    return (down[:, x] + (down[:, x + 1] - down[:, x]) * (columns - x)).astype(F32)
