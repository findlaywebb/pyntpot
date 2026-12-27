"""The three feathers of the sheet: how each grows, and its pattern as washes.

A pattern is a function of how far up the shaft and how far out along its barb a point is, and gives a wash from 0 to 1.
The bars are as the kinds have them, and copy no one feather.

It is a table for `feathers.py`, not a picture.
"""

import dataclasses
from collections.abc import Callable

import numpy as np
from feather_kit import Feather, Vane

type Pattern = Callable[[Vane, np.ndarray], np.ndarray]


@dataclasses.dataclass(frozen=True, kw_only=True)
class Kind:
    """A feather, its washes in the order they are laid, and how dark each barb is drawn.

    `ragged` is how far one barb's piece of the pattern is out of step with the next, as a share of the shaft. `done` is how far up
    the shaft the colour begins: 0 for a finished feather. `bars` are where a pencil would mark the pattern.
    """

    feather: Feather
    marks: tuple[tuple[Pattern, dict[str, float]], ...]
    dark: Pattern
    ink: str
    horn: dict[str, float]
    ragged: float
    done: float = 0.0
    bars: tuple[float, ...] = ()
    down_count: int = 90
    down_long: float = 120.0


def _eased(field: np.ndarray, low: float, high: float) -> np.ndarray:
    """A field from 0 at one value to 1 at another."""
    return np.clip((field - low) / (high - low), 0, 1)


def _all(v: Vane, soft: np.ndarray) -> np.ndarray:
    """The ground: all of it, uneven."""
    return 0.86 + 0.14 * soft


def _barred(v: Vane, soft: np.ndarray, places: np.ndarray, wide: float, bend: float) -> np.ndarray:
    """Bars across both vanes at places up the shaft, swept back as they go out, no two of a width."""
    out = np.zeros_like(v.up)
    rng = np.random.default_rng(len(places))
    for place in places:
        broad = wide * rng.uniform(0.62, 1.38)
        swept = bend * v.out * np.where(v.side == 0, 1.0, 0.7) + rng.normal(0, 0.10) * wide
        off = np.abs(v.up - place + swept + 0.10 * wide * soft) / (broad * (1 - 0.35 * v.out))
        out = np.maximum(out, 1 - _eased(off, 0.75, 1.15))
    return out


_BARS = np.concatenate([np.linspace(0.17, 0.80, 21), np.linspace(0.825, 0.955, 6)])
PHEASANT_BARS = _BARS + np.random.default_rng(5).normal(0, 0.0035, len(_BARS))


def _pheasant_bars(v: Vane, soft: np.ndarray) -> np.ndarray:
    """Narrow black bars, dying out short of the rim."""
    return _barred(v, soft, PHEASANT_BARS, 0.0042, 0.010) * (1 - _eased(v.out, 0.62, 0.86))


def _pheasant_halo(v: Vane, soft: np.ndarray) -> np.ndarray:
    """Chestnut beside each bar."""
    return _barred(v, soft, PHEASANT_BARS + 0.0045, 0.0085, 0.010) * (1 - _eased(v.out, 0.70, 0.95))


def _pheasant_rim(v: Vane, soft: np.ndarray) -> np.ndarray:
    """The loose rosy fringe."""
    return _eased(v.out + 0.08 * soft, 0.60, 0.95) * (1 - _eased(v.up, 0.80, 0.97))


def _pheasant_dark(v: Vane, soft: np.ndarray) -> np.ndarray:
    """How dark its barbs are."""
    return 0.24 + 0.85 * _pheasant_bars(v, soft) + 0.16 * _pheasant_halo(v, soft) + 0.10 * v.side


OWL_BARS = np.array([0.255, 0.345, 0.435, 0.525, 0.615, 0.705, 0.79, 0.87, 0.945])


def _owl_bars(v: Vane, soft: np.ndarray) -> np.ndarray:
    """Broad brown bars, soft at their edges and freckled between."""
    freckle = 0.30 * _eased(
        np.sin(v.up * 610 + 5 * soft) * np.sin(v.out * 23 + 6 * soft), 0.35, 0.9
    )
    return np.maximum(_barred(v, soft, OWL_BARS, 0.027, 0.03), freckle)


def _owl_edge(v: Vane, soft: np.ndarray) -> np.ndarray:
    """The outer vane and the tip are greyer and darker."""
    return np.clip(0.55 * (v.side == 0) + 0.6 * _eased(v.up + 0.05 * v.out, 0.90, 1.0), 0, 1)


def _owl_pale(v: Vane, soft: np.ndarray) -> np.ndarray:
    """The inner vane pales to its rim."""
    return (v.side == 1) * _eased(v.out, 0.55, 1.0) * 0.8


def _owl_dark(v: Vane, soft: np.ndarray) -> np.ndarray:
    """How dark its barbs are."""
    return 0.20 + 0.62 * _owl_bars(v, soft) + 0.16 * _owl_edge(v, soft) - 0.10 * _owl_pale(v, soft)


def _phase(v: Vane, soft: np.ndarray) -> np.ndarray:
    """How far through one of the jay's bars a point is: 0 where it is palest, to 1 at the end of the black."""
    return (v.up * 25 - 0.5 * v.out + 0.12 * soft) % 1


def _jay(v: Vane) -> np.ndarray:
    """The barred part: the outer vane above the grey of its foot, and a little over the shaft at the tip."""
    return (v.side == 0) * _eased(v.up, 0.27, 0.36)


def _jay_blue(v: Vane, soft: np.ndarray) -> np.ndarray:
    """The blue, deepening through each bar."""
    p = _phase(v, soft)
    return _jay(v) * (0.18 + 0.82 * _eased(p, 0.12, 0.60))


def _jay_black(v: Vane, soft: np.ndarray) -> np.ndarray:
    """The black that ends each bar, and the whole of the inner vane."""
    p = _phase(v, soft)
    bar = _eased(p, 0.62, 0.72) * (1 - _eased(p, 0.965, 1.0))
    inner = (
        (v.side == 1)
        * _eased(v.up + 0.10 * soft, 0.22, 0.42)
        * (0.90 - 0.30 * _eased(v.out, 0.7, 1))
    )
    # The black has a gloss on it, along the barbs that catch the light.
    gloss = _eased(np.sin(v.up * 9 + 1.6 * v.out + 1.2 * soft), 0.35, 1.0) * (1 - v.out) ** 0.5
    return np.maximum(_jay(v) * bar, inner * (1 - 0.34 * gloss))


def _jay_foot(v: Vane, soft: np.ndarray) -> np.ndarray:
    """The grey at the foot of the vane."""
    return 1 - _eased(v.up + 0.05 * soft, 0.24, 0.40)


def _jay_dark(v: Vane, soft: np.ndarray) -> np.ndarray:
    """How dark its barbs are."""
    return 0.14 + 0.88 * _jay_black(v, soft) + 0.16 * _jay_blue(v, soft) + 0.1 * _jay_foot(v, soft)


PHEASANT = Kind(
    feather=Feather(
        shaft=((190, 2250), (1050, 1810), (2100, 1230), (3120, 290)),
        wide=(
            ((0, 70), (0.12, 92), (0.30, 128), (0.55, 118), (0.80, 78), (0.95, 30), (1, 5)),
            ((0, 74), (0.12, 100), (0.30, 142), (0.55, 128), (0.80, 82), (0.95, 32), (1, 5)),
        ),
        lean=((0, 50), (0.3, 42), (0.8, 32), (1, 14)),
        down=0.065,
        vane=0.125,
        thick=21,
        apart=3.7,
        splits=(
            (0, 0.215, 24),
            (0, 0.47, 13),
            (0, 0.70, 18),
            (1, 0.33, 15),
            (1, 0.565, 30),
            (1, 0.60, 9),
            (1, 0.86, 10),
        ),
        seed=31,
    ),
    marks=(
        (_all, {"raw_sienna": 0.24, "yellow_ochre": 0.20}),
        (_pheasant_rim, {"potters_pink": 0.26, "perylene_maroon": 0.16}),
        (_pheasant_halo, {"burnt_sienna": 0.46}),
        (_pheasant_bars, {"paynes_grey": 0.66, "burnt_sienna": 0.42}),
    ),
    dark=_pheasant_dark,
    ink="#3a2718",
    horn={"raw_sienna": 0.26, "burnt_sienna": 0.16},
    ragged=0.0011,
    down_count=420,
    down_long=150,
)
JAY = Kind(
    feather=Feather(
        shaft=((420, 1290), (520, 1010), (700, 700), (1010, 330)),
        wide=(
            ((0, 60), (0.2, 84), (0.45, 104), (0.75, 98), (0.91, 66), (0.97, 34), (1, 10)),
            ((0, 74), (0.2, 124), (0.45, 158), (0.75, 144), (0.91, 88), (0.97, 42), (1, 10)),
        ),
        lean=((0, 58), (0.4, 47), (0.85, 34), (0.96, 21), (1, 5)),
        down=0.09,
        vane=0.215,
        thick=15,
        apart=4.0,
        splits=((0, 0.52, 13), (1, 0.44, 26), (1, 0.71, 15), (0, 0.83, 7)),
        seed=47,
    ),
    marks=(
        (_jay_foot, {"paynes_grey": 0.20, "raw_sienna": 0.10}),
        (_jay_blue, {"cerulean": 0.40, "ultramarine": 0.44}),
        (_jay_black, {"paynes_grey": 0.74, "indigo": 0.34, "burnt_sienna": 0.20}),
    ),
    dark=_jay_dark,
    ink="#1d1f2a",
    horn={"burnt_sienna": 0.34, "paynes_grey": 0.42},
    ragged=0.0030,
    down_count=340,
    down_long=150,
)
OWL = Kind(
    feather=Feather(
        shaft=((1330, 2240), (1780, 2130), (2380, 2020), (3040, 1500)),
        wide=(
            ((0, 40), (0.2, 66), (0.5, 86), (0.8, 84), (0.93, 62), (0.98, 32), (1, 11)),
            ((0, 90), (0.2, 172), (0.5, 206), (0.8, 178), (0.93, 104), (0.98, 42), (1, 11)),
        ),
        lean=((0, 60), (0.4, 50), (0.85, 40), (0.96, 24), (1, 5)),
        down=0.10,
        vane=0.175,
        thick=20,
        apart=3.8,
        splits=((1, 0.62, 24), (1, 0.80, 14), (0, 0.72, 10), (1, 0.33, 18), (0, 0.44, 8)),
        seed=59,
    ),
    marks=(
        (_all, {"raw_sienna": 0.20, "yellow_ochre": 0.10}),
        (_owl_edge, {"burnt_sienna": 0.16, "paynes_grey": 0.18}),
        (_owl_bars, {"burnt_sienna": 0.46, "paynes_grey": 0.34}),
    ),
    dark=_owl_dark,
    ink="#35261b",
    horn={"burnt_sienna": 0.30, "raw_sienna": 0.22},
    ragged=0.0024,
    done=0.49,
    bars=tuple(float(at + side) for at in OWL_BARS for side in (-0.024, 0.024)),
    down_long=130,
)
FEATHERS = (PHEASANT, JAY, OWL)
