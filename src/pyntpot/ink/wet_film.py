"""The water on a sheet of paper, what it carries and what it has put down, on a coarse grid.

Key types: `Ground`, what the water runs over: the paper's height, and the slow unevenness of how
it drinks, dries and buckles; `Load`, one pigment of a wash, afloat and put down; `Film`, the water,
the damp and the loads. `cell_means` brings a field down to the grid.

A cell is a third of the paper's tooth, and 3 full-size pixels at the least. What is finer than
that is brought back from the paper when a wash dries (`pyntpot.ink.wet_drying`).

It moves nothing: `pyntpot.ink.wet_flow` does.

Invariants: every field is `float32`, one value a cell; the ground does not change; a film's total of
a pigment is changed only by laying and lifting.
"""

from dataclasses import dataclass

import numpy as np

from pyntpot.ink.keyed import keyed_rng
from pyntpot.ink.noise import F32, blur
from pyntpot.ink.paper_kinds import PaperKind, bumps
from pyntpot.ink.pigment_behaviour import Behaviour
from pyntpot.ink.pigment_table import Pigment

#: The smallest cell, in full-size pixels.
LEAST_CELL = 3
#: How deep a film has to stand beside dry paper before it runs on, on sized paper, and how
#: unevenly along an edge.
_GRIP, _GRIP_SPREAD = 0.5, 0.6
#: How much deeper it has to stand on a paper with no dark edge, where water is not drawn up into a
#: dome and is as deep at its edge as in its middle.
_UNDOMED = 1.6
#: How unevenly a wash's edge dries before its middle, along it.
_EDGE_SPREAD = 0.6
#: How uneven the paper is in how easily water runs over it, how fast it dries and how it buckles.
_EASE, _AIRY, _COCKLE = 0.22, 0.14, 0.16
#: How uneven the paper is in how readily a pigment settles, from patch to patch, sized and raw.
_CLUSTER, _CLUSTER_RAW = 0.45, 0.15
#: How unevenly colour runs through a wet wash.
_FINGER, _FINGER_MOST = 1.3, 2.6
#: The eddies a drop makes in a wet wash: how wide, in cells, and how strong each is.
_EDDIES = ((19.0, 0.8), (9.0, 0.5))
#: How thin a film may be before wet paper stops passing water on, and how unevenly.
_SHUT, _SHUT_SPREAD = 0.08, 0.9
#: How rough a wash dries: about what, how much that comes and goes over a large sheet, its least and
#: most, and over how many cells it does. Without it a large wash is mottled alike everywhere.
_ROUGH, _ROUGH_SPREAD, _ROUGHS, _ROUGH_AT = 0.45, 0.5, (0.08, 1.3), ((130, 0.8), (60, 0.5))
#: How deep water must stand to run on over paper that is damp and no longer wet, how unevenly,
#: and the sizes of that, in cells.
_HALTS, _HALTS_SPREAD, _HALTS_AT = 0.22, 1.1, ((18, 0.8), (7, 0.6), (3, 0.3))
#: The most freely water passes anywhere: more, at the rate `wet_flow` runs at, and a level film
#: would ring from cell to cell and never lie still.
_MOST_EASE = 1.15
#: How strongly the fibres of raw paper lead the water.
_LED = 0.2
#: How far, in cells, water laid on is rounded into a dome, and how much of it on a paper that
#: holds the edge.
_DOME, _DOMED = (6.0, 2.5), 0.6
#: The room a dome's blur reaches into, in cells.
REACH = 18


def cell_means(field: np.ndarray, cell: int) -> np.ndarray:
    """The mean of a field over each cell; a last cell that runs off the sheet repeats its edge."""
    h, w = field.shape
    if h % cell or w % cell:
        field = np.pad(field, ((0, -h % cell), (0, -w % cell)), mode="edge")
    rows, columns = field.shape[0] // cell, field.shape[1] // cell
    return field.reshape(rows, cell, columns, cell).mean((1, 3), dtype=F32)


class Ground:
    """What the water runs over.

    Attributes:
        kind: The kind of paper.
        cell: A cell's side, in full-size pixels.
        shape: The grid's rows and columns.
        height: The paper's height, a cell's mean, 0 to 1.
        ease_down: How easily water passes each cell and the one below it.
        ease_across: How easily it passes each cell and the one to its right.
        grip: How deep a film stands before it runs on over dry paper.
        airy: How fast each part dries, about 1.
        edge: How strongly each part of a wash's edge dries before its middle, about 1.
        cockle: How high the sheet stands where it is wet and buckles.
        cluster: How readily each part takes a settling pigment, about 1.
        finger: How readily colour spreads through each part of a wet wash, about 1.
        stir: The eddies a drop makes in a wet wash, as a stream function.
    """

    def __init__(self, height: np.ndarray, kind: PaperKind, seed: int) -> None:
        """The ground of a sheet, from its evenly spread height at full size."""
        self.kind = kind
        self.cell = max(round(kind.tooth_px / 3), LEAST_CELL)
        self.height = cell_means(height, self.cell)
        self.shape: tuple[int, int] = (self.height.shape[0], self.height.shape[1])
        self._seed = seed
        sizing = F32(kind.sizing)
        steady = max(kind.cockle, 0.3)
        slow = self._bumps("slow", (22, 0.4), (9, 0.7), (4, 0.5))
        grain = (self.height - self.height.mean()) / max(float(self.height.std()), 1e-6)
        ease = np.exp(sizing * F32(_EASE * steady) * slow + (1 - sizing) * F32(_LED) * grain)
        root = np.sqrt(np.clip(ease, 0.05, 4.0, dtype=F32))
        self.ease_down = np.minimum(root[1:] * root[:-1], F32(_MOST_EASE))
        self.ease_across = np.minimum(root[:, 1:] * root[:, :-1], F32(_MOST_EASE))
        held = _GRIP * (1 + _UNDOMED * (1 - min(kind.rim, 1.0)))
        self.grip = F32(held) * sizing * np.exp(F32(_GRIP_SPREAD) * slow)
        rough = np.clip(
            F32(_ROUGH) + F32(_ROUGH_SPREAD) * self._bumps("rough", *_ROUGH_AT), *_ROUGHS
        )
        self.shut = F32(_SHUT * kind.sizing) * np.exp(
            F32(_SHUT_SPREAD) * rough * self._bumps("shut", (13, 0.6), (5.5, 0.6), (3, 0.4))
        )
        self.halts = (F32(_HALTS) * sizing) * np.exp(
            F32(_HALTS_SPREAD) * self._bumps("halts", *_HALTS_AT)
        )
        self.airy = np.exp(F32(_AIRY * steady) * self._bumps("airy", (19, 0.7), (7, 0.7)))
        self.edge = F32(kind.rim) * np.exp(F32(_EDGE_SPREAD) * self._bumps("edge", (24, 1.0)))
        buckle = self._bumps("cockle", (46, 0.7), (17, 0.5))
        self.cockle = F32(_COCKLE * kind.sizing * kind.cockle) * rough * buckle
        patchy = F32(_CLUSTER_RAW + (_CLUSTER - _CLUSTER_RAW) * kind.sizing)
        self.cluster = np.exp(patchy * self._bumps("cluster", (17, 0.75), (8, 0.65)))
        runs = np.exp(F32(_FINGER) * self._bumps("finger", (5, 0.85), (11, 0.55)) - F32(0.5))
        self.finger = np.minimum(runs, F32(_FINGER_MOST))
        # A size divided by its slope, so that its share is its speed whatever its width.
        eddies = [(across, speed * across / 4.4) for across, speed in _EDDIES]
        self.stir = self._bumps("stir", *eddies)

    def close(self, masked: np.ndarray) -> None:
        """Shut the ground to water where it is masked.

        Args:
            masked: How much of each full-size pixel is under masking fluid, 0 to 1.
        """
        free = 1 - cell_means(masked, self.cell)
        self.ease_down *= np.minimum(free[1:], free[:-1])
        self.ease_across *= np.minimum(free[:, 1:], free[:, :-1])

    def _bumps(self, name: str, *sizes: tuple[float, float]) -> np.ndarray:
        """One of the ground's slow fields: bumps so many cells apart, each size at its share."""
        field = np.zeros(self.shape, F32)
        for i, (across, share) in enumerate(sizes):
            rng = keyed_rng(self._seed, "wet ground", name, i)
            field += F32(share) * bumps(self.shape, across, rng)
        return field


@dataclass
class Load:
    """One pigment of a wash, in density a cell.

    Attributes:
        pigment: The pigment.
        behaviour: How it behaves in water.
        afloat: What the water carries.
        settled: What has sunk out of it.
        stranded: What it left where it dried.
    """

    pigment: Pigment
    behaviour: Behaviour
    afloat: np.ndarray
    settled: np.ndarray
    stranded: np.ndarray

    @property
    def fields(self) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """The three of them."""
        return self.afloat, self.settled, self.stranded


class Film:
    """The water on a sheet, and what it carries and has put down.

    Attributes:
        ground: What it runs over.
        water: How deep it stands: 1 is a full wash.
        damp: How wet the paper under it is, 0 to 1.
        wetted: The deepest it has stood.
        laid: How much has been let down on it, in all.
        last: When it was last wet, by `clock`.
        clock: How long the film has run, in drying times.
        poured: Whether water has been let down since it last ran.
        loads: The pigments laid so far, by name, in the order first laid.
    """

    def __init__(self, ground: Ground) -> None:
        """A dry sheet with nothing on it."""
        self.ground = ground
        self.water = np.zeros(ground.shape, F32)
        self.damp = np.zeros(ground.shape, F32)
        self.wetted = np.zeros(ground.shape, F32)
        self.laid = np.zeros(ground.shape, F32)
        self.last = np.zeros(ground.shape, F32)
        self.clock = 0.0
        self.poured = False
        self.loads: dict[str, Load] = {}

    def load(self, pigment: Pigment, behaviour: Behaviour) -> Load:
        """The load of a pigment, empty when it is new to the wash."""
        found = self.loads.get(pigment.name)
        if found is None:
            afloat, settled, stranded = (np.zeros(self.ground.shape, F32) for _ in range(3))
            found = Load(pigment, behaviour, afloat, settled, stranded)
            self.loads[pigment.name] = found
        return found

    def pour(self, at: tuple[slice, slice], water: np.ndarray, touched: np.ndarray) -> None:
        """Water let down on some of the cells, drawn up into a dome where its edge is held.

        Args:
            at: The cells.
            water: The depth laid on each, with `REACH` cells of room about it.
            touched: The share of each that the brush touched.
        """
        domed = F32(_DOMED * min(self.ground.kind.rim, 1.0))
        for sigma in _DOME:
            dome = blur(water, sigma) * touched
            rounded = dome * F32(float(water.sum()) / max(float(dome.sum()), 1e-6))
            water = (1 - domed) * water + domed * rounded
        self.water[at] += water
        self.poured = True
        self.laid[at] += water
        damp = self.damp[at]
        np.maximum(damp, np.minimum(touched * F32(1.5), 1), out=damp)
