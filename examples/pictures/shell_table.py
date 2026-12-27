"""The twelve shells of the plate: what each is, its four numbers, its relief, its colours and where it lies.

The four numbers were fitted by eye to the look of each kind, and measure no specimen. Positions and sizes are in
full-size pixels of the plate, and the shells are not to one scale.

It is a table for `shells_by_number.py`, not a picture.
"""

import dataclasses
from collections.abc import Callable

import numpy as np
from shell_kit import Coil, Pose, Relief, View

type Pattern = Callable[[View, np.ndarray], np.ndarray]
type Mix = dict[str, float]


def ribbed(count: float, height: float, sharp: float = 6) -> Relief:
    """Ribs across the growth of the shell, so many to a turn."""

    def relief(turn: np.ndarray, around: np.ndarray) -> np.ndarray:
        ridge = np.maximum(np.cos(turn * count + 0.35 * np.sin(around)), 0) ** sharp
        return 1 + height * ridge

    return relief


def fluted(count: int, height: float, uneven: float = 0.0) -> Relief:
    """Ribs that run out from the beak to the margin, `count` in all, some stronger than others."""

    def relief(turn: np.ndarray, around: np.ndarray) -> np.ndarray:
        bent = around + uneven * np.sin(5 * around + 1) / count
        ridge = np.abs(np.cos(bent * count / 2)) ** 0.8
        strong = 1 + uneven * np.sin(7 * around + 2) * np.sin(3 * around)
        steps = 1 - 0.006 * np.maximum(np.sin(turn * 90), 0) ** 4
        return (1 + height * ridge * strong) * steps

    return relief


def corded(count: float, height: float) -> Relief:
    """Fine cords that wind with the shell."""

    def relief(turn: np.ndarray, around: np.ndarray) -> np.ndarray:
        return 1 + height * np.cos(around * count) * np.ones_like(turn)

    return relief


def eased(field: np.ndarray, low: float | np.ndarray, high: float | np.ndarray) -> np.ndarray:
    """A field from 0 at one value to 1 at another."""
    return np.clip((field - low) / (high - low), 0, 1)


def flames(view: View, soft: np.ndarray) -> np.ndarray:
    """A nautilus's red-brown flames: none near the mouth, wider and forked towards the outer edge behind it."""
    turn, side = view.turn, np.abs(np.sin(view.around))
    wave = np.sin(9.3 * turn + 1.7 * side + 0.8 * np.sin(2.3 * turn) + 1.5 * soft)
    narrow = 0.62 - 0.75 * eased(-turn, 1.6, 5.0) + 0.35 * side**3
    return eased(wave, narrow, narrow + 0.16) * eased(-turn, 1.55 + 0.5 * soft, 2.3 + 0.5 * soft)


def bands(places: tuple[float, ...], width: float, broken: float) -> Pattern:
    """Bands that wind with the shell, at angles round the mouth, flecked where growth stopped."""

    def pattern(view: View, soft: np.ndarray) -> np.ndarray:
        out = np.zeros_like(soft)
        flecks = np.sin(view.turn * 23 + 4 * np.sin(view.around * 5) + 5 * soft)
        around = np.where(view.around > np.pi, view.around - 2 * np.pi, view.around)
        for place in places:
            off = around - place - 0.05 * soft
            out = np.maximum(out, 1 - eased(np.abs(off), width * 0.6, width))
        return out * (1 - broken * eased(flecks, 0.1, 0.7))

    return pattern


def mottled(count: float, wide: float) -> Pattern:
    """Clouds and flames of a second colour, broken as they run out to the edge."""

    def pattern(view: View, soft: np.ndarray) -> np.ndarray:
        wave = np.sin(view.turn * count + 2.2 * np.sin(view.around * 2.5) + 1.8 * soft)
        return eased(wave, 1 - wide, 1.3 - wide)

    return pattern


def holes(place: float) -> Pattern:
    """An ormer's row of breathing holes, open near the mouth and healed over farther back."""

    def pattern(view: View, soft: np.ndarray) -> np.ndarray:
        nth = view.turn / 0.115
        along = (nth - np.round(nth) + 0.08 * soft) / 0.30
        off = (view.around - place) / 0.055
        open_ = 1 - 0.75 * eased(-view.turn, 0.75, 0.95)
        return eased(-np.hypot(along, off), -1.0, -0.7) * open_

    return pattern


def zones(count: float) -> Pattern:
    """Bands along the lines of growth, where one season ended and the next began."""

    def pattern(view: View, soft: np.ndarray) -> np.ndarray:
        return eased(np.sin(view.turn * count + 0.9 * soft), 0.2, 0.9)

    return pattern


@dataclasses.dataclass(frozen=True, kw_only=True)
class Kind:
    """One shell on the plate.

    `every` is how many radians of growth lie between two of its engraved lines. `ground` is its colour, `marks` its
    patterns with theirs, and `mouth` the colour inside. `drawing` is where the diagram of its axis stands, from the
    middle of the shell, and `name_at` its name.
    """

    name: str
    coil: Coil
    pose: Pose
    ground: Mix
    drawing: tuple[float, float]
    name_at: tuple[float, float]
    every: float = 0.09
    marks: tuple[tuple[Pattern, Mix], ...] = ()
    mouth: Mix = dataclasses.field(default_factory=lambda: {"potters_pink": 0.10})


KINDS = (
    Kind(
        name="Nautilus pompilius",
        coil=Coil(w=3.2, d=0.03, t=0, s=1.1, turns=2.6),
        pose=Pose(x=900, y=830, size=1150, tip=80, yaw=-20, roll=-24),
        ground={"naples_yellow": 0.10, "raw_sienna": 0.06},
        marks=((flames, {"burnt_sienna": 0.62, "perylene_maroon": 0.10}),),
        mouth={"potters_pink": 0.12, "blue_verditer": 0.05},
        drawing=(-430, 640),
        name_at=(-150, 640),
        every=0.040,
    ),
    Kind(
        name="Turritella communis",
        coil=Coil(w=1.2, d=0.02, t=7.0, s=1.05, turns=15, relief=corded(9, 0.04)),
        pose=Pose(x=3030, y=640, size=900, yaw=-8, roll=9),
        ground={"yellow_ochre": 0.22, "burnt_sienna": 0.16},
        marks=((bands((0.2,), 0.5, 0.4), {"burnt_sienna": 0.22}),),
        drawing=(-275, 440),
        name_at=(-20, 530),
        every=0.16,
    ),
    Kind(
        name="Epitonium clathrus",
        coil=Coil(w=1.37, d=0.02, t=4.3, s=1.12, turns=9, relief=ribbed(9, 0.15, 8)),
        pose=Pose(x=2440, y=640, size=640, yaw=-10, roll=-8),
        ground={"naples_yellow": 0.12},
        marks=((bands((0.75, -0.1, -0.8), 0.13, 0.5), {"burnt_sienna": 0.30}),),
        drawing=(-225, 350),
        name_at=(10, 390),
        every=0.075,
    ),
    Kind(
        name="Architectonica perspectiva",
        coil=Coil(w=1.42, d=0.30, t=0.70, s=0.62, turns=7.5, relief=corded(6, 0.012)),
        pose=Pose(x=1840, y=390, size=590, yaw=-15, tip=38, roll=4),
        ground={"yellow_ochre": 0.20, "potters_pink": 0.10},
        marks=(
            (bands((1.75, 0.55), 0.17, 0.85), {"burnt_sienna": 0.60}),
            (bands((1.35,), 0.12, 0.0), {"burnt_sienna": 0.28}),
        ),
        drawing=(-300, 250),
        name_at=(0, 270),
        every=0.085,
    ),
    Kind(
        name="Dactylioceras commune",
        coil=Coil(w=1.62, d=0.60, t=0, s=1.0, turns=5.6, relief=ribbed(38, 0.065, 3)),
        pose=Pose(x=1880, y=1170, size=590, tip=84, yaw=-30, roll=36),
        ground={"raw_sienna": 0.20, "paynes_grey": 0.22},
        drawing=(-270, 370),
        name_at=(0, 385),
        every=0.052,
        mouth={"paynes_grey": 0.2},
    ),
    Kind(
        name="Cornu aspersum",
        coil=Coil(w=1.95, d=0.0, t=1.55, s=1.0, turns=4.6),
        pose=Pose(x=500, y=1880, size=500, yaw=-14, tip=10, roll=6),
        ground={"yellow_ochre": 0.26, "raw_sienna": 0.10},
        marks=(
            (
                bands((1.15, 0.62, 0.05, -0.5, -1.0), 0.16, 0.65),
                {"burnt_sienna": 0.5, "indigo": 0.2},
            ),
        ),
        drawing=(-230, 290),
        name_at=(10, 285),
        every=0.050,
        mouth={"naples_yellow": 0.12, "potters_pink": 0.10},
    ),
    Kind(
        name="Littorina littorea",
        coil=Coil(w=1.85, d=0.0, t=2.15, s=1.18, turns=5.2, relief=corded(14, 0.008)),
        pose=Pose(x=1070, y=1850, size=400, yaw=-14, roll=-5),
        ground={"paynes_grey": 0.36, "sap_green": 0.12, "raw_sienna": 0.16},
        marks=((bands((1.0, 0.5, 0.0, -0.5), 0.1, 0.3), {"indigo": 0.32}),),
        drawing=(-215, 275),
        name_at=(10, 275),
        every=0.075,
        mouth={"burnt_sienna": 0.26},
    ),
    Kind(
        name="Planorbarius corneus",
        coil=Coil(w=1.9, d=0.38, t=0, s=1.25, turns=4.6),
        pose=Pose(x=1600, y=1900, size=430, tip=78, yaw=-20, roll=20),
        ground={"burnt_sienna": 0.34, "sap_green": 0.12},
        marks=((mottled(3, 0.7), {"burnt_sienna": 0.14}),),
        drawing=(-262, 285),
        name_at=(0, 280),
        every=0.045,
    ),
    Kind(
        name="Spirula spirula",
        coil=Coil(w=2.1, d=0.60, t=0, s=1.0, turns=2.5, relief=ribbed(30, -0.05, 14)),
        pose=Pose(x=2090, y=1880, size=300, tip=76, yaw=-60, roll=30),
        ground={"naples_yellow": 0.08, "blue_verditer": 0.05},
        drawing=(-215, 305),
        name_at=(0, 300),
        every=0.11,
    ),
    Kind(
        name="Cerastoderma edule",
        coil=Coil(w=3e4, d=0.0, t=0.22, s=1.12, turns=0.8, relief=fluted(26, 0.045)),
        pose=Pose(x=2520, y=1590, size=500, yaw=180, roll=-78, tip=6),
        ground={"naples_yellow": 0.16, "yellow_ochre": 0.16},
        marks=((zones(62), {"burnt_sienna": 0.24}),),
        drawing=(-240, 335),
        name_at=(10, 335),
        every=0.012,
    ),
    Kind(
        name="Haliotis tuberculata",
        coil=Coil(w=13, d=0.02, t=0.42, s=0.72, turns=2.2, relief=corded(34, 0.006)),
        pose=Pose(x=3060, y=1590, size=480, yaw=225, tip=36, roll=-38),
        ground={"sap_green": 0.14, "burnt_sienna": 0.24},
        marks=((mottled(5, 0.6), {"perylene_maroon": 0.28}), (holes(0.62), {"indigo": 0.95})),
        drawing=(-245, 330),
        name_at=(30, 330),
        every=0.022,
    ),
    Kind(
        name="Antalis entalis",
        coil=Coil(w=900, d=0.86, t=0, s=1.0, turns=0.24),
        pose=Pose(x=2620, y=2200, size=520, tip=80, yaw=20, roll=30),
        ground={"naples_yellow": 0.10, "potters_pink": 0.05},
        drawing=(-265, 180),
        name_at=(10, 170),
        every=0.030,
    ),
)
