"""Water moving over paper and drying, and pigment moving with it.

Key function: `flow`, which lets a film run and dry for a number of steps. `STEPS` is how many a
film 1 deep takes to dry.

The water is a thin film with no momentum, so what passes between two cells is the difference of
their levels times how freely a film that deep runs. Four things make the marks of a wash:

- **Dry sized paper holds a film back** until it stands deep beside it: a hard edge, a bead, a run.
- **A wash dries from its edge**, and the water that goes to replace it carries pigment there.
- **Colour spreads into clear water**, further where the wash stands deeper and unevenly from place to
  place: a drop let into a wet wash fingers out, and an even wash is not moved.
- **Heavy pigment sinks into the hollows**; what is still afloat when a cell dries is left there.

It lays nothing and dries nothing back to the plate.

Source: `thin-film` in docs/explanation/references.md.
Source: `edge-pinning` in docs/explanation/references.md.

Invariants: no pigment is made or lost; no field goes under 0; two wet places with dry paper between
them do not feel each other.
"""

from collections.abc import Iterator
from dataclasses import dataclass, field

import numpy as np

from pyntpot.ink.noise import F32, blur
from pyntpot.ink.wet_film import Film, Load

#: The steps a film 1 deep takes to dry.
STEPS = 170
#: How many steps run before the wet boxes and the drying edges are found afresh.
_AFRESH = 4
#: How many rows are worked at a time, so that they stay in the processor's cache.
_STRIP = 48
#: The room about a wet box, in cells, and the gap over which two are worked apart.
_ROOM, _GAP = 8, 18
#: A piece is whole when it has been looked along both ways and not cut.
_AXES = 2
#: Under this depth a cell is wet paper and no longer a film; under the second it is dry.
_WET, _DRY = 0.004, 0.006
#: How fast a film runs: the rate, and what of a cell can leave through one side in a step.
_RATE, _MOST = 0.48, 0.42
#: How a film's running rises with its depth: with its square, and singly on sized and raw paper.
_DEEP, _THIN, _SOAKED = 1.6, 0.10, 0.90
#: What the fibres of raw paper hold, and how far pigment lags the water there.
_HELD, _LAG = 0.10, 0.45
#: What pigment spreads by itself, and by its rating, and in raw paper, in a film 1 deep.
_SPREAD, _SPREAD_RATED, _SPREAD_RAW = 0.02, 0.12, 0.10
#: The most that can spread through one side in a step without ringing.
_MOST_SPREAD = 0.24
#: How spreading rises with a pigment's strength in the water, from its least.
_STRONG, _WEAK = 1.5, 0.15
#: How much faster a wash dries at its edge than in its middle, and how wide that edge is in cells.
_EDGE, _EDGE_CELLS = 6.0, 2.5
#: What dry paper drinks in a step, and how damp that makes it.
_DRINK, _DAMPS = 0.04, 2.5
#: How far the paper's own height lifts the water, and how far damp paper lets go of an edge.
_RELIEF, _LETS_GO = 0.008, 0.82
#: What moving and standing water lifts, and the most it lifts in a step.
_SCOUR, _STIR, _MOST_LIFTED = 1.6, 0.04, 0.45
#: How lifting rises with a pigment's blossom.
_LOOSE, _LOOSE_RATED = 0.35, 1.1
#: How fast a pigment sinks, and by its granulation, and in raw paper.
_SINK, _SINK_RATED, _SINK_RAW = 0.0026, 0.038, 0.024

Box = tuple[slice, slice]


def flow(film: Film, steps: int, tilt: tuple[float, float]) -> None:
    """Let the water run and dry.

    Args:
        film: The film, changed in place.
        steps: How many steps; `STEPS` is one drying time.
        tilt: How steeply the board falls to the right and down the sheet.
    """
    buffers = _Buffers()
    for start in range(0, steps, _AFRESH):
        count = min(_AFRESH, steps - start)
        patches = [_Patch(film, box, buffers, tilt) for box in _boxes(film.water > _WET)]
        if not patches:
            _air(film, steps - start)
            return
        for _ in range(count):
            for patch in patches:
                patch.step()
        _air(film, count)


def _air(film: Film, steps: int) -> None:
    """Dry the paper wherever no water stands on it, over the whole sheet."""
    film.damp -= (film.water <= _WET) * F32(0.9 * steps / STEPS)
    np.maximum(film.damp, 0, out=film.damp)


def _boxes(wet: np.ndarray) -> Iterator[Box]:
    """The wet parts of the grid, each in a box with some room, split where a gap is wide."""
    waiting = [(0, 0, wet, 0, 0)]
    while waiting:
        y, x, part, axis, uncut = waiting.pop()
        filled = np.flatnonzero(part.any(1 - axis))
        if not len(filled):
            continue
        cuts = np.flatnonzero(np.diff(filled) > _GAP)
        starts, ends = filled[np.r_[0, cuts + 1]], filled[np.r_[cuts, -1]] + 1
        uncut = uncut + 1 if len(starts) == 1 else 1
        for a, b in zip(starts, ends, strict=True):
            piece = part[a:b] if axis == 0 else part[:, a:b]
            top, left = (y + a, x) if axis == 0 else (y, x + a)
            if uncut > _AXES:
                yield _with_room(top, piece.shape[0]), _with_room(left, piece.shape[1])
            else:
                waiting.append((top, left, piece, 1 - axis, uncut))


def _with_room(start: int, length: int) -> slice:
    """A stretch with some room before and after it; a slice stops at the grid's end by itself."""
    return slice(int(max(start - _ROOM, 0)), int(start + length + _ROOM))


class _Buffers:
    """Arrays kept from step to step, so that a step allocates none."""

    def __init__(self) -> None:
        """None yet."""
        self._kept: dict[tuple[str, tuple[int, ...], bool], np.ndarray] = {}

    def like(self, name: str, field: np.ndarray) -> np.ndarray:
        """A kept array of a field's shape, laid out in memory as it is."""
        turned = field.strides[0] < field.strides[1]
        key = name, field.shape, turned
        found = self._kept.get(key)
        if found is None:
            found = np.empty(field.shape, F32, order="F" if turned else "C")
            self._kept[key] = found
        return found


@dataclass
class _Row:
    """Some rows of cells and what each needs for passing water to the row below it.

    The same thing turned on its side passes water across.
    """

    water: np.ndarray
    level: np.ndarray
    ease: np.ndarray
    open: np.ndarray
    grip: np.ndarray
    finger: np.ndarray
    afloat: list[np.ndarray] = field(default_factory=list)
    runs: list[np.ndarray] = field(default_factory=list)


class _Patch:
    """A wet part of the sheet, stepped on its own."""

    def __init__(self, film: Film, box: Box, buffers: _Buffers, tilt: tuple[float, float]) -> None:
        """The part of a film in a box, with what the next few steps hold still."""
        ground = film.ground
        self._kind, self._raw = ground.kind, 1 - ground.kind.sizing
        self._keep, self._tilt = buffers, tilt
        self._water, self._damp = film.water[box], film.damp[box]
        self._wetted = film.wetted[box]
        self._loads = [
            (load, [part[box] for part in load.fields])
            for load in film.loads.values()
            if any(part[box].any() for part in load.fields)
        ]
        rows, columns = self._water.shape
        y, x = box[0].start, box[1].start
        self._ease_down = ground.ease_down[y : y + rows - 1, box[1]]
        self._ease_across = ground.ease_across[box[0], x : x + columns - 1]
        self._height, self._finger = ground.height[box], ground.finger[box]
        self._cluster = ground.cluster[box]
        wet = (self._water > _WET).astype(F32)
        bare = np.clip(1 - blur(wet, _EDGE_CELLS), 0, 1)
        self._drying = (ground.airy[box] + F32(_EDGE) * bare * ground.edge[box]) * F32(0.92 / STEPS)
        self._open = np.clip(self._water * F32(12), 0, 1)
        self._grip = ground.grip[box] * (1 - F32(_LETS_GO) * self._damp)
        lift = F32(_RELIEF * self._kind.depth * self._kind.sizing)
        self._bed = lift * self._height + ground.cockle[box] * self._damp
        self._moved = np.zeros_like(self._water)
        self._runs = [
            np.minimum(self._finger * F32(self._spread(load)), F32(_MOST_SPREAD))
            for load, _ in self._loads
        ]

    def _spread(self, load: Load) -> float:
        """How far a pigment spreads by itself in a step."""
        return _SPREAD + _SPREAD_RATED * load.behaviour.diffusion + _SPREAD_RAW * self._raw

    def step(self) -> None:
        """One step: water passes down, then across, then dries, lifts and lets fall."""
        self._moved.fill(0)
        level = np.add(self._water, self._bed, out=self._keep.like("level", self._water))
        self._pass_down(level)
        np.add(self._water, self._bed, out=level)
        for top in range(0, self._water.shape[0], _STRIP):
            rows = slice(top, top + _STRIP)
            self._pass_across(level[rows], rows)
            self._dry(rows)

    def _row(self, rows: slice, level: np.ndarray, ease: np.ndarray) -> _Row:
        """Some rows of the patch."""
        return _Row(
            self._water[rows],
            level,
            ease,
            self._open[rows],
            self._grip[rows],
            self._finger[rows],
            [parts[0][rows] for _, parts in self._loads],
            [run[rows] for run in self._runs],
        )

    def _pass_down(self, level: np.ndarray) -> None:
        """Pass water and pigment between each row and the next.

        A strip's last row is left owed what the strip passed it until the next strip has been
        worked, so that every row passes on what it held at the start.
        """
        fields = [self._water, *(parts[0] for _, parts in self._loads)]
        owed: list[np.ndarray] = []
        last = self._water.shape[0] - 1
        for top in range(0, last, _STRIP):
            end = min(top + _STRIP, last)
            rows = slice(top, end + 1)
            passed = self._exchange(self._row(rows, level[rows], self._ease_down[top:end]), 1)
            for part, late in zip(fields, owed, strict=False):
                part[top] += late
            for part, moved in zip(fields, passed, strict=True):
                part[top:end] -= moved
                part[top + 1 : end] += moved[:-1]
            owed = [moved[-1].copy() for moved in passed]
            water = np.abs(passed[0], out=passed[0])
            self._moved[top:end] += water
            self._moved[top + 1 : end + 1] += water
        for part, late in zip(fields, owed, strict=False):
            part[last] += late

    def _pass_across(self, level: np.ndarray, rows: slice) -> None:
        """Pass water and pigment between each cell and the one to its right."""
        upright = self._row(rows, level, self._ease_across[rows])
        turned = _Row(
            upright.water.T,
            upright.level.T,
            upright.ease.T,
            upright.open.T,
            upright.grip.T,
            upright.finger.T,
            [part.T for part in upright.afloat],
            [part.T for part in upright.runs],
        )
        passed = self._exchange(turned, 0)
        for part, moved in zip([turned.water, *turned.afloat], passed, strict=True):
            part[:-1] -= moved
            part[1:] += moved
        water = np.abs(passed[0], out=passed[0])
        across = self._moved[rows].T
        across[:-1] += water
        across[1:] += water

    def _exchange(self, row: _Row, way: int) -> list[np.ndarray]:
        """What passes from each row of cells to the next: the water, then each pigment."""
        flowing = self._flowing(row, way)
        thin = np.maximum(row.water, F32(1e-4), out=self._keep.like("thin", row.water))
        share = np.reciprocal(thin, out=thin)
        forth, back = self._keep.like("forth", flowing), self._keep.like("back", flowing)
        lag = F32(1 - _LAG * self._raw)
        np.multiply(np.maximum(flowing, 0, out=forth), lag, out=forth)
        np.multiply(np.minimum(flowing, 0, out=back), lag, out=back)
        both = np.minimum(row.water[:-1], row.water[1:], out=self._keep.like("both", flowing))
        both *= np.minimum(both, 1, out=self._keep.like("shallow", flowing))
        passed = [flowing]
        for i, (part, run) in enumerate(zip(row.afloat, row.runs, strict=True)):
            strength = np.multiply(part, share, out=self._keep.like("strength", part))
            moved = self._spreading(strength, self._keep.like(f"moved{i}", flowing))
            moved *= both
            moved *= run[:-1]
            other = np.multiply(forth, strength[:-1], out=self._keep.like("other", flowing))
            moved += other
            moved += np.multiply(back, strength[1:], out=other)
            passed.append(moved)
        return passed

    def _spreading(self, strength: np.ndarray, out: np.ndarray) -> np.ndarray:
        """How hard a pigment spreads from each row to the next: harder where it is stronger.

        That is what keeps the front of a drop a front, where even spreading would blur it.
        """
        drive = np.add(strength[:-1], strength[1:], out=self._keep.like("drive", out))
        drive *= F32(_STRONG)
        drive += F32(_WEAK)
        np.minimum(drive, 1, out=drive)
        np.subtract(strength[:-1], strength[1:], out=out)
        out *= drive
        return out

    def _flowing(self, row: _Row, way: int) -> np.ndarray:
        """The water that passes from each row of cells to the next, held to what a cell can give."""
        keep, water = self._keep, row.water
        drop = np.subtract(row.level[:-1], row.level[1:], out=keep.like("drop", row.ease))
        drop += F32(self._tilt[way])
        onward = keep.like("onward", drop)
        np.copyto(onward, drop > 0)
        depth = _picked(onward, water[:-1], water[1:], keep.like("depth", drop))
        free = np.subtract(depth, F32(_HELD * self._raw), out=keep.like("free", drop))
        np.maximum(free, 0, out=free)
        speed = np.multiply(free, F32(_DEEP), out=keep.like("speed", drop))
        speed += F32(_THIN + _SOAKED * self._raw)
        speed *= free
        np.minimum(speed, 1, out=speed)
        drop *= speed
        drop *= row.ease
        drop *= F32(_RATE)
        if self._raw < 1:
            held = _picked(onward, row.grip[1:], row.grip[:-1], keep.like("held", drop))
            gate = np.subtract(depth, held, out=held)
            gate *= 5
            np.clip(gate, 0, 1, out=gate)
            np.maximum(
                gate,
                _picked(onward, row.open[1:], row.open[:-1], keep.like("over", drop)),
                out=gate,
            )
            drop *= gate
        depth *= F32(_MOST)
        np.minimum(drop, depth, out=drop)
        return np.maximum(drop, np.negative(depth, out=depth), out=drop)

    def _dry(self, rows: slice) -> None:
        """Dry some rows a step: water leaves, and pigment is lifted, sinks or is stranded."""
        keep, water = self._keep, self._water[rows]
        spare = keep.like("spare", water)
        np.maximum(self._wetted[rows], water, out=self._wetted[rows])
        water -= np.minimum(self._drying[rows], water, out=spare)
        if self._raw < 1:
            damp = self._damp[rows]
            np.multiply(np.subtract(1, damp, out=spare), F32(_DRINK), out=spare)
            water -= np.minimum(spare, water, out=spare)
            damp += np.multiply(spare, F32(_DAMPS), out=spare)
        dry = keep.like("dry", water)
        np.copyto(dry, water < _DRY)
        wet = np.subtract(1, dry, out=keep.like("wet", water))
        water *= wet
        lifting = self._moved[rows]
        lifting *= F32(_SCOUR)
        lifting += np.multiply(np.minimum(water, 1, out=spare), F32(_STIR), out=spare)
        np.minimum(lifting, F32(_MOST_LIFTED), out=lifting)
        for load, parts in self._loads:
            self._settle(load, [part[rows] for part in parts], lifting, rows)
            afloat, _, stranded = (part[rows] for part in parts)
            stranded += np.multiply(afloat, dry, out=spare)
            afloat *= wet

    def _settle(
        self, load: Load, parts: list[np.ndarray], lifting: np.ndarray, rows: slice
    ) -> None:
        """Lift some of what a pigment has put down, and let some of what is afloat sink."""
        afloat, settled, stranded = parts
        spare = self._keep.like("spare", afloat)
        nature = load.behaviour
        loose = F32((_LOOSE + _LOOSE_RATED * nature.blossom) * (1 - 0.8 * self._raw))
        for part in (settled, stranded):
            np.multiply(part, lifting, out=spare)
            spare *= loose
            np.subtract(part, spare, out=part)
            afloat += spare
        sinking = np.subtract(F32(0.5), self._height[rows], out=spare)
        sinking *= F32(1.2 * nature.granulation)
        sinking += 1
        sinking *= F32(_SINK + _SINK_RATED * nature.granulation + _SINK_RAW * self._raw)
        sinking *= self._cluster[rows]
        sinking *= afloat
        afloat -= sinking
        settled += sinking


def _picked(first: np.ndarray, yes: np.ndarray, no: np.ndarray, out: np.ndarray) -> np.ndarray:
    """One field where a mask is 1 and another where it is 0."""
    np.subtract(yes, no, out=out)
    out *= first
    out += no
    return out
