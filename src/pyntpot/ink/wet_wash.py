"""A wash worked while it is wet: laid, left, dropped into, tilted, lifted and let dry.

Key type: `WetWash`. Lay water and pigment on a sheet of a `kind`, wait, lay more, and `dry` it into
layers for `composite`. Hard edges, soft ones, backruns, grain and beads come of the water moving
over the paper; none is asked for.

On a level board a large wash has quiet stretches and rough ones and no direction: a slow drift of
tone comes of a tilt, or of an amount that varies.

It lays no brush stroke: a brush hands its marks to `lay`. It paints no paper: `paper_plate`
does. A layer another function painted neither wets it nor is felt by it.

Invariants: the arrays it is handed are not changed; the same calls give the same layers; a
proof is the print brought down, and costs as much, because it is worked at full size.
"""

import math
from collections.abc import Mapping

import numpy as np
from PIL import Image

from pyntpot.ink.checks import checked
from pyntpot.ink.compositing import PigmentLayer
from pyntpot.ink.noise import F32
from pyntpot.ink.paper_kinds import paper_kind
from pyntpot.ink.pigment_behaviour import behaviour
from pyntpot.ink.pigment_registry import pigment
from pyntpot.ink.pigment_table import Pigment
from pyntpot.ink.sheet import Sheet, rgb
from pyntpot.ink.wet_burst import burst
from pyntpot.ink.wet_drying import PaperFace, dried
from pyntpot.ink.wet_film import REACH, Film, Ground, cell_means
from pyntpot.ink.wet_flow import STEPS, flow
from pyntpot.ink.wet_touch import FULL_TOUCH, Touched

#: The longest a wash is left to dry of itself, in drying times.
_LONGEST = 12
#: What a thirsty brush pressed on the paper reaches of it, as a dryness.
_THIRSTY = 0.25

#: How far a drop's own water is drawn out with its colour, as a pigment's diffusion.
_WATER_RUNS = 0.4


class WetWash:
    """A wash on a sheet, worked while it is wet.

    Source: `thin-film` in docs/explanation/references.md.

    Attributes:
        sheet: The paper, which has a `kind`.
    """

    def __init__(
        self,
        sheet: Sheet,
        *,
        tilt: tuple[float, float] = (0.0, 0.0),
        masked: np.ndarray | None = None,
        seed: int = 0,
    ) -> None:
        """A dry sheet, ready to be laid on.

        Args:
            sheet: The paper. It has a `kind`, which says how it takes water.
            tilt: How steeply the board falls to the right and down the sheet: 0.15 grades a wash,
                0.4 draws a heavy bead to its foot, 0.9 makes it run. What a bead holds over a density
                of 1 does not show, which at 0.4 is about 6 per cent of the pigment.
            masked: Where masking fluid keeps the paper white, `(h, w)`, 0 to 1. Water does not
                cross it, though some seeps through a line under 5 full-size pixels wide, or 9 on
                rough paper, and paint dries darker against it as at any edge.
            seed: What the paper's unevenness is drawn from, with the sheet's own seed.

        Raises:
            ValueError: When the sheet has no `kind`, the tilt is not finite, or `masked` is not the
                sheet's shape, is not finite or goes under 0.
        """
        if sheet.kind is None or sheet._bed is None:
            raise ValueError("a wet wash needs a sheet with a kind, such as Sheet(kind='cold')")
        self.sheet = sheet
        self._full = sheet._full
        kind = paper_kind(sheet.kind)
        relief, height = sheet._bed
        self._face = PaperFace.of(relief, height, kind.tooth_px)
        mixed = sheet.seed * 1009 + seed
        self._film = Film(Ground(height, kind, mixed))
        self._touched = Touched(height, kind, mixed)
        self._owed = 0.0
        if masked is not None:
            hidden = np.minimum(_field("masked", masked, (sheet.h, sheet.w)), 1)
            hidden = _resized(hidden, self._full)
            self._film.ground.close(hidden)
            self._touched.free = 1 - hidden
        self.tilt(*tilt)

    def lay(
        self,
        *,
        water: np.ndarray,
        pigments: Mapping[str | Pigment, float | np.ndarray],
        box: tuple[int, int, int, int] | None = None,
    ) -> None:
        """Lay what a brush leaves: water, and pigment in it.

        What it is laid into may be dry or wet. Lay a group of marks made in one go and then `wait`
        once: a wait moves everything that is wet on the sheet.

        Args:
            water: How deep the water stands at each pixel: 1 for a full wash, about 0.5 for a quick
                stroke, 5 or 6 for a drop that hangs from the brush. 0 is where the brush did
                not touch the paper, so the gaps of a dry brush are zeros.
            pigments: How much of each pigment, by name or as a `Pigment`: a density, which is about
                what it dries to where it stays. A number is laid wherever there is water, however
                shallow; an array is the shape of `water`. None at all is clean water.
            box: The part of the sheet the arrays are of, `(x0, y0, x1, y1)` in render pixels, as a
                brush mark has it. `None` is the whole sheet.

        Raises:
            ValueError: When an array is not the shape of its box, the box is not on the sheet, a
                value is under 0 or not finite, a pigment lies where there is no water, or a
                pigment is not known or is not the one of its name already in the wash.
        """
        h, w = self.sheet.h, self.sheet.w
        x0, y0, x1, y1 = (0, 0, w, h) if box is None else box
        if not (0 <= x0 <= x1 <= w and 0 <= y0 <= y1 <= h):
            raise ValueError(f"box {box} is not on a sheet {w} by {h}")
        shape = (y1 - y0, x1 - x0)
        water = _field("water", water, shape)
        laid = []
        for paint, amount in self._amounts(pigments, shape):
            if isinstance(amount, np.ndarray) and (amount[water <= 0] > 0).any():
                raise ValueError(f"{paint.name} is laid where there is no water")
            laid.append((paint, np.where(water > 0, F32(amount), F32(0))))
        if not water.any():
            return
        top, left, foot, right = (round(at / self.sheet.scale) for at in (y0, x0, y1, x1))
        size = max(foot - top, 1), max(right - left, 1)
        self._put((top, left), _resized(water, size), [(p, _resized(a, size)) for p, a in laid])

    def fill(
        self,
        cover: np.ndarray,
        pigments: Mapping[str | Pigment, float | np.ndarray],
        *,
        water: float = 1.0,
        dryness: float | np.ndarray = 0.0,
    ) -> None:
        """Fill an area with one wide brush: `lay` for a mask.

        A mask has a cut edge and a brush does not. A loaded brush leaves an edge that runs smooth and
        catches on the paper here and there; a dry one touches the paper's peaks alone.

        It is for areas. A line one pixel wide gets no paint, and one of two pixels about half; draw a line
        with a brush, or `lay` it.

        Args:
            cover: The area, `(h, w)`, 0 to 1.
            pigments: How much of each pigment, as `lay` takes it.
            water: How deep the water stands. It is over 0 where there is any pigment.
            dryness: 0 for a loaded brush to 1 for one dragged nearly dry; an array dries it
                along the way.

        Raises:
            ValueError: When an array is not the sheet's shape, a value is under 0 or not finite, a
                `dryness` is over 1, a pigment has no water to lie in, or one is not known or is not
                the one of its name already in the wash.
        """
        shape = (self.sheet.h, self.sheet.w)
        cover = _field("cover", cover, shape)
        checked("water", water)
        dry = checked("dryness", dryness, shape)
        if np.max(dry) > 1:
            raise ValueError(f"dryness is 0 to 1, got {np.max(dry)}")
        named = self._amounts(pigments, shape)
        for paint, amount in named:
            if water == 0 and np.any(amount):
                raise ValueError(f"{paint.name} is laid where there is no water: water is 0")
        full = self._full
        touch = self._touched.under(_resized(np.minimum(cover, 1), full), _carried(dry, full))
        laid = [(paint, touch * _carried(amount, full)) for paint, amount in named]
        self._put((0, 0), touch * F32(water), laid)

    def wait(self, drying_times: float) -> None:
        """Let the water run and dry.

        Args:
            drying_times: How long. A full wash is dry at about 1.2. 0.02 to 0.05 passes between two
                quick strokes. Water let in at 0.4 leaves a pale bloom, and at 1 a hard line round it.

        Raises:
            ValueError: When it is under 0 or not finite.
        """
        checked("drying_times", drying_times)
        owed = self._owed + drying_times * STEPS
        steps = int(owed)
        self._owed = owed - steps
        flow(self._film, steps, self._tilt)

    def tilt(self, x: float, y: float) -> None:
        """Tilt the board, from now on.

        Args:
            x: How steeply it falls to the right.
            y: How steeply it falls down the sheet.

        Raises:
            ValueError: When either is not finite.
        """
        if not (math.isfinite(x) and math.isfinite(y)):
            raise ValueError(f"tilt is two finite numbers, got {x}, {y}")
        self._tilt = (float(x), float(y))

    def lift(self, cover: np.ndarray, *, strength: float = 0.9) -> None:
        """Take water and pigment up with a thirsty brush.

        Args:
            cover: Where it is pressed, `(h, w)`, 0 to 1.
            strength: What it takes of the water under it. It takes less of a pigment that stains.

        Raises:
            ValueError: When `cover` is not the sheet's shape or has a value under 0 or not
                finite, or `strength` is not in 0 to 1.
        """
        cover = _field("cover", cover, (self.sheet.h, self.sheet.w))
        if not 0 <= strength <= 1:
            raise ValueError(f"strength is 0 to 1, got {strength}")
        touch = self._touched.under(_resized(np.minimum(cover, 1), self._full), _THIRSTY)
        taken = cell_means(touch, self._film.ground.cell) * F32(strength)
        self._film.water *= 1 - taken
        for load in self._film.loads.values():
            holds = F32(load.behaviour.staining)
            load.afloat *= 1 - taken * (1 - F32(0.6) * holds)
            load.settled *= 1 - taken * (1 - holds)
            load.stranded *= 1 - taken * (1 - holds)

    def dry(self) -> list[PigmentLayer]:
        """Let it dry, and take it off as layers.

        Returns:
            A layer a pigment, in the order they were first laid, for `composite`. The wash is
            left bare and the paper dry: what is laid next is a new wash, whose layers go after
            these.
        """
        layers: list[PigmentLayer] = []
        for paint, density in self._taken_off():
            layer = density, rgb(paint.colour)
            layers.append(layer if paint.transparency is None else (*layer, paint.transparency))
        return layers

    def dry_by_pigment(self) -> dict[str, np.ndarray]:
        """Let it dry, and take it off as `dry` does, but as a density by pigment name.

        Returns:
            Each pigment's name and its density, `(h, w)`, 0 to 1, in the order they were first
            laid: what `dry` puts in its layers.
        """
        return {paint.name: density for paint, density in self._taken_off()}

    def _taken_off(self) -> list[tuple[Pigment, np.ndarray]]:
        """Each pigment and what it dried to, on the sheet's own grid; the sheet is left bare."""
        film, size = self._film, (self.sheet.h, self.sheet.w)
        flow(film, _LONGEST * STEPS, self._tilt)
        densities = dried(film, self._face, self._touched) if film.loads else []
        taken = [
            (load.pigment, _resized(density, size))
            for load, density in zip(film.loads.values(), densities, strict=True)
        ]
        self._film = Film(film.ground)
        self._touched.clear()
        self._owed = 0.0
        return taken

    def _amounts(
        self, pigments: Mapping[str | Pigment, float | np.ndarray], shape: tuple[int, int]
    ) -> list[tuple[Pigment, float | np.ndarray]]:
        """Each pigment looked up, with its amount checked.

        A wash keeps what it holds of a pigment by the pigment's name, so two of one name are refused.
        """
        held = {load.pigment.name: load.pigment for load in self._film.loads.values()}
        named = []
        for ref, amount in pigments.items():
            paint = pigment(ref)
            if held.setdefault(paint.name, paint) != paint:
                raise ValueError(
                    f"there is another {paint.name} in this wash, which keeps its pigments by name: "
                    f"give yours a name of its own, as dataclasses.replace(paint, name=...) does"
                )
            named.append((paint, checked(paint.name, amount, shape)))
        return named

    def _put(
        self,
        corner: tuple[int, int],
        water: np.ndarray,
        amounts: list[tuple[Pigment, np.ndarray]],
    ) -> None:
        """Lay full-size arrays whose top left is at a corner: only the cells they wet are read."""
        rows, columns = np.flatnonzero(water.any(1)), np.flatnonzero(water.any(0))
        if not len(rows):
            return
        film, cell = self._film, self._film.ground.cell
        part = (
            _whole_cells(corner[0] + rows[0], corner[0] + rows[-1] + 1, cell, self._full[0]),
            _whole_cells(corner[1] + columns[0], corner[1] + columns[-1] + 1, cell, self._full[1]),
        )
        deep = self._touched.freed(_set_in(water, corner, part), part)
        touch = np.clip(deep * F32(FULL_TOUCH), 0, 1)
        self._touched.mark(part, touch, film)
        room, inner = _with_room(part, cell, film.ground.shape)
        wet, stir = np.minimum(film.water[room], 1), film.ground.stir[room]

        def on_cells(field: np.ndarray, diffusion: float) -> np.ndarray:
            """A field's mean over each cell, drawn out through whatever is wet there."""
            cells = np.zeros(wet.shape, F32)
            cells[inner] = cell_means(field, cell)
            return burst(cells, wet, stir, diffusion) if wet.any() else cells

        for paint, amount in amounts:
            nature = behaviour(paint.name)
            laid = self._touched.freed(_set_in(amount, corner, part), part)
            film.load(paint, nature).afloat[room] += on_cells(laid, nature.diffusion)
        touched = np.zeros(wet.shape, F32)
        touched[inner] = cell_means(touch, cell)
        film.pour(room, on_cells(deep, _WATER_RUNS), np.maximum(touched, wet))


def _field(name: str, value: np.ndarray, shape: tuple[int, int]) -> np.ndarray:
    """An array of a shape, finite and not under 0, as `float32`, or a refusal that names it."""
    if np.shape(value) != shape:
        raise ValueError(f"{name} has shape {np.shape(value)}, and its box is {shape}")
    return checked(name, np.asarray(value), shape)


def _resized(field: np.ndarray, shape: tuple[int, int]) -> np.ndarray:
    """A field on another grid: averaged down, or carried up smoothly."""
    if field.shape == shape:
        return field
    down = Image.Resampling.BOX if shape[0] < field.shape[0] else Image.Resampling.BILINEAR
    return np.asarray(Image.fromarray(field.astype(F32, copy=False)).resize(shape[::-1], down), F32)


def _carried(value: float | np.ndarray, shape: tuple[int, int]) -> float | np.ndarray:
    """A number as it is, or a field on another grid."""
    return _resized(value, shape) if isinstance(value, np.ndarray) else value


def _whole_cells(start: int, stop: int, cell: int, most: int) -> slice:
    """The pixels of every cell a stretch reaches into, and of two cells more at either end."""
    first, last = int(start) // cell - 2, math.ceil(stop / cell) + 2
    return slice(max(first, 0) * cell, min(last * cell, most))


def _with_room(
    part: tuple[slice, slice], cell: int, shape: tuple[int, int]
) -> tuple[tuple[slice, slice], tuple[slice, slice]]:
    """The cells of a part of the sheet with room about them, and where the part lies in those."""
    room, inner = [], []
    for one, most in zip(part, shape, strict=True):
        first, last = one.start // cell, math.ceil(one.stop / cell)
        start = max(first - REACH, 0)
        room.append(slice(start, min(last + REACH, most)))
        inner.append(slice(first - start, last - start))
    return (room[0], room[1]), (inner[0], inner[1])


def _set_in(field: np.ndarray, corner: tuple[int, int], part: tuple[slice, slice]) -> np.ndarray:
    """A part of the sheet with a field whose top left is at a corner set in it, zeros round it."""
    out = np.zeros([one.stop - one.start for one in part], F32)
    source, target = [], []
    for at, one, length in zip(corner, part, field.shape, strict=True):
        first, last = max(at, one.start), min(at + length, one.stop)
        source.append(slice(first - at, last - at))
        target.append(slice(first - one.start, last - one.start))
    out[tuple(target)] = field[tuple(source)]
    return out
