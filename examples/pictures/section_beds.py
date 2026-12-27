"""The rocks under the road from Yr Wyddfa to London: which bed is where, and how each is coloured.

`section` reads the line: how high the ground is at 801 points and which rock is under each. Only that is measured. How
the beds lie below is drawn by one rule: a point under the ground is in the oldest bed that comes to the surface within
reach of it along the dip. So no bed ever lies on a younger one. Where the rocks are younger eastward the rule makes
them dip east, and where a younger bed lies among older ones it makes a basin, as the folds of Wales are.

`coloured` paints the beds as William Smith had his map painted, strongest along the foot of each bed and fading upward,
so that the eye sees which lies on which.
"""

from dataclasses import dataclass
from itertools import pairwise
from pathlib import Path

import numpy as np
from data_by_hand_kit import noise
from painting_kit import layer

from pyntpot.ink import PigmentLayer, Sheet, blurred, misfit, ramp, wash

DATA = Path(__file__).parent / "data" / "history" / "section.npz"


@dataclass(frozen=True)
class Bed:
    """A bed or a run of them: the codes the map has for it, what it is mixed of, and what it is made of."""

    codes: tuple[str, ...]
    mixed: dict[str, float]
    rock: str


#: The beds, oldest first. The map's 39 units are drawn as twenty.
BEDS = (
    Bed(("X",), {"perylene_maroon": 0.20, "paynes_grey": 0.16}, "slate"),
    Bed(("E1",), {"burnt_sienna": 0.62, "perylene_maroon": 0.34}, "slate"),
    Bed(("O1", "O2", "O3"), {"paynes_grey": 0.18, "ultramarine": 0.16}, "slate"),
    Bed(("O4", "O5"), {"ultramarine": 0.22, "perylene_maroon": 0.12}, "slate"),
    Bed(("Otf",), {"quinacridone_rose": 0.26, "burnt_sienna": 0.26}, "slate"),
    Bed(("S1", "S2"), {"paynes_grey": 0.22, "raw_sienna": 0.10}, "slate"),
    Bed(("S3", "S4"), {"cerulean": 0.16, "paynes_grey": 0.10}, "slate"),
    Bed(("D1",), {"burnt_sienna": 0.42, "perylene_maroon": 0.10}, "sandstone"),
    Bed(("C6", "C8"), {"paynes_grey": 0.44, "burnt_sienna": 0.06}, "coal"),
    Bed(("P1",), {"yellow_ochre": 0.36, "burnt_sienna": 0.20}, "sandstone"),
    Bed(("T1",), {"quinacridone_rose": 0.16, "burnt_sienna": 0.32}, "sandstone"),
    Bed(("T2",), {"quinacridone_rose": 0.17, "burnt_sienna": 0.17}, "clay"),
    Bed(("J1",), {"ultramarine": 0.30, "indigo": 0.08}, "clay"),
    Bed(("J2", "J3"), {"yellow_ochre": 0.46}, "limestone"),
    Bed(("J4",), {"indigo": 0.20}, "clay"),
    Bed(("J6",), {"raw_sienna": 0.18, "paynes_grey": 0.18}, "clay"),
    Bed(("J7",), {"yellow_ochre": 0.40}, "limestone"),
    Bed(("K4",), {"sap_green": 0.34, "ultramarine": 0.12}, "clay"),
    Bed(("K5", "K6"), {"sap_green": 0.24}, "chalk"),
    Bed(("G2", "G3"), {"raw_sienna": 0.36, "perylene_maroon": 0.06}, "clay"),
)
#: Rock that came up molten through the beds, in no layer of its own.
MOLTEN = ("OS", "CP")
#: How far the beds run across for each pixel they go down, at these distances in kilometres.
DIP = ((0, 95, 104, 114, 150, 220, 321), (0.33, 0.30, 0.34, 0.62, 1.5, 2.4, 3.0))


#: How far to each side the lowest ground is looked for, in full-size pixels: three kilometres.
NEAR = 28


@dataclass(frozen=True)
class Section:
    """The land and the beds in full-size pixels, a value for each pixel across.

    Attributes:
        left: Where the section begins.
        foot: How far down it is drawn.
        land: How far down the page the ground is.
        base: How far down the bottom of each bed is, `(beds + 1, across)`; the last row is the ground.
        necks: The outline of each neck of molten rock.
    """

    left: float
    foot: float
    land: np.ndarray
    base: np.ndarray
    necks: list[np.ndarray]


def section(box: tuple[float, float, float, float], sea: float, metre: float) -> Section:
    """The section drawn in a box, with the sea at a height on the page and so many pixels to a metre."""
    left, _, right, foot = box
    with np.load(DATA) as data:
        far, high, codes = data["distance"], data["height"], data["unit_map_code"][data["unit"]]
    x = np.arange(round(right - left) + 1.0)
    at = far / far[-1] * x[-1]
    land = sea - metre * np.interp(x, at, high)
    ages = np.full(len(codes), -1)
    for age, bed in enumerate(BEDS):
        ages[np.isin(codes, bed.codes)] = age
    # A bed only one point wide, under half a kilometre, is too narrow to draw: the bed beside it is drawn instead.
    ages = ages[_nearest(ages >= 0)]
    ages = ages[_nearest(np.concatenate([[long > 1] * long for _, long in _runs(ages)]))]
    age = ages[np.abs(at[None] - x[:, None]).argmin(1)]
    dip = np.interp(x / x[-1] * far[-1], *DIP)
    base = [np.full(len(x), 4.0 * foot)]
    sway = 9 * (noise((2, len(x)), (2, 300), 7)[0] - 0.5)
    # A bed runs from under the valleys by the place where it comes up, not from the hill it may come up on: from a hill
    # it would be a skin under the turf on the far side, and its edge would show in the wrong place.
    valleys = np.lib.stride_tricks.sliding_window_view(
        np.pad(land, NEAR, mode="edge"), 2 * NEAR + 1
    ).max(1)
    rounded = blurred(land[None].repeat(2, 0), 12)[0]
    for older in range(1, len(BEDS)):
        comes_up = np.flatnonzero(age < older)
        away = np.abs(x[:, None] - comes_up[None])
        along = away / dip[comes_up][None]
        bed = (valleys[comes_up][None] + along * (1 - 0.10 * np.minimum(along / 500, 1))).min(1)
        edge = (land[comes_up][None] + np.maximum(2.2 * away, 1.5 * along)).min(1)
        down = bed + sway * np.clip((bed - land) / 120, 0, 1)
        down = blurred(np.minimum(down, edge)[None].repeat(2, 0), 3)[0]
        seen = rounded + 4 + 0.6 * np.minimum(away.min(1), 26)
        base.append(np.where(age < older, land, np.maximum(np.maximum(down, seen), land + 3)))
    base.append(land)
    molten = np.isin(codes, MOLTEN)
    necks = [
        _neck(at[first], at[first + long], land, foot, 50 + first) + np.array([left, 0])
        for first, long in _runs(molten)
        if molten[first] and long > 1
    ]
    return Section(left, foot, land, np.array(base), necks)


def _runs(values: np.ndarray) -> list[tuple[int, int]]:
    """Where each run of one value begins, and how long it is."""
    cuts = [0, *(np.flatnonzero(np.diff(values.astype(int))) + 1).tolist(), len(values)]
    return [(first, after - first) for first, after in pairwise(cuts)]


def _nearest(kept: np.ndarray) -> np.ndarray:
    """For each point, which of those kept is nearest."""
    those = np.flatnonzero(kept)
    return those[np.abs(those[None] - np.arange(len(kept))[:, None]).argmin(1)]


def _neck(begins: float, ends: float, land: np.ndarray, foot: float, seed: int) -> np.ndarray:
    """The outline of a neck of molten rock, narrower and wandering as it goes down."""
    top = land[round((begins + ends) / 2)]
    down = np.linspace(0, 1, 60)
    strays = noise((2, 60), (2, 14), seed)[0] - 0.5
    middle = (begins + ends) / 2 + 70 * strays * down
    half = (
        (ends - begins)
        / 2
        * (0.12 + 0.30 * (1 - down) + 0.58 * np.exp(-6 * down))
        * (0.85 + 0.6 * noise((2, 60), (2, 6), seed + 1)[0])
    )
    y = top - 4 + down * (foot - 80 - top)
    return np.concatenate([np.stack([middle - half, y], 1), np.stack([middle + half, y], 1)[::-1]])


def coloured(drawn: Section, sheet: Sheet) -> list[PigmentLayer]:
    """The beds in washes, a layer for each pigment."""
    k = sheet.scale
    begins, wide = round(drawn.left * k), round(len(drawn.land) * k)
    x = np.linspace(0, len(drawn.land) - 1, wide)
    base = np.stack([np.interp(x, np.arange(len(drawn.land)), row) for row in drawn.base])
    y = (np.arange(sheet.h, dtype=np.float32)[:, None] + 0.5) / k
    bodies: dict[str, np.ndarray] = {}
    covers: dict[str, np.ndarray] = {}
    for n, bed in enumerate(BEDS):
        cover, tone = _bed_tone(y, base[n], base[n + 1], drawn.foot, (k, 60 + 9 * n))
        for name, strength in bed.mixed.items():
            body = bodies.setdefault(name, np.zeros((sheet.h, sheet.w), np.float32))
            whole = covers.setdefault(name, np.zeros((sheet.h, sheet.w), np.float32))
            body[:, begins : begins + wide] += strength * tone * cover
            whole[:, begins : begins + wide] = np.maximum(whole[:, begins : begins + wide], cover)
    return [
        layer(
            wash(covers[name], sheet, body=np.minimum(body, 0.95), pool=0.10 * covers[name]), name
        )
        for name, body in bodies.items()
    ]


def _bed_tone(
    y: np.ndarray, base: np.ndarray, top: np.ndarray, foot: float, scale_and_seed: tuple[float, int]
) -> tuple[np.ndarray, np.ndarray]:
    """Where a bed is and how strongly it is laid: twice along its foot, once above that, and thin at the top."""
    k, seed = scale_and_seed
    wide = len(base)

    def strayed(by: float, cell: float, more: int) -> np.ndarray:
        return by * (noise((2, wide), (2, cell * k), seed + more)[0] - 0.5)

    low = np.minimum(base, foot) + strayed(7, 90, 1) + strayed(3, 17, 2)
    high = top + strayed(6, 110, 3) + strayed(3, 15, 4)
    cover = (
        np.clip((low - y) * k + 0.5, 0, 1) * np.clip((y - high) * k + 0.5, 0, 1) * (base - top > 1)
    )
    steep = np.hypot(1, np.gradient(base) * k)
    above = np.maximum(base - y, 0) / steep
    room = np.clip((base - top) / steep / 70, 0.25, 1)
    row = np.clip(above / 2, 0, 119).astype(int)
    streaks = noise((120, wide), (3.5, 260 * k), seed + 5)[row, np.arange(wide)[None]]
    along_foot = np.exp(-((above / (13 * room)) ** 1.4)) * (0.75 + 0.5 * streaks)
    second = ramp(1.25 - above / (48 * room) + 0.9 * (streaks - 0.5), 0.0, 0.55)
    return cover, 0.40 + 0.34 * second + 0.95 * along_foot


def necks_coloured(drawn: Section, sheet: Sheet, mask: np.ndarray) -> list[PigmentLayer]:
    """The necks of molten rock in crimson, over the beds they came up through, let go as they go down."""
    y, ground = _down_the_page(drawn, sheet)
    fading = 1 - ramp(y - ground, 40, 300)
    cover = misfit(mask, miss_px=1.5, scale=sheet.scale, seed=91) * np.clip(y - ground + 2, 0, 1)
    pool = 0.12 * cover * fading
    return [
        layer(wash(cover, sheet, body=strength * fading, pool=pool), name)
        for name, strength in (("quinacridone_rose", 0.26), ("perylene_maroon", 0.24))
    ]


def shaded(drawn: Section, sheet: Sheet) -> list[PigmentLayer]:
    """Smith's brown: a stroke of it under the turf, and one along the foot of the section, drawn out upward with water.

    It has no upper edge, which would read as another bed.
    """
    y, ground = _down_the_page(drawn, sheet)
    k, wide = sheet.scale, sheet.w
    across = np.arange(wide) / k - drawn.left
    inside = (across >= 0) & (across <= len(drawn.land) - 1) & (y >= ground) & (y <= drawn.foot)
    # The ground's own edge blurred is as deep on a cliff as on a plain.
    under = blurred((y >= ground).astype(np.float32), 5 * k)
    pressed = 0.55 + 0.9 * noise((2, wide), (2, 60 * k), 301)[0]
    turf = np.clip(2 - 2 * under, 0, 1) ** 1.3 * pressed
    over = drawn.foot - y
    slow, quick = (noise((2, wide), (2, cell * k), 310 + cell)[0] - 0.5 for cell in (330, 46))
    drawn_out = np.exp(-((np.maximum(over, 0) / (40 * (1 + 0.5 * slow + 0.12 * quick))) ** 1.15))
    brown = 0.46 * turf + 0.40 * drawn_out
    cover = inside.astype(np.float32)
    return [
        layer(wash(cover, sheet, body=np.minimum(strength * brown * inside, 0.9), pool=0.0), name)
        for name, strength in (("burnt_sienna", 0.95), ("paynes_grey", 0.80))
    ]


def _down_the_page(drawn: Section, sheet: Sheet) -> tuple[np.ndarray, np.ndarray]:
    """How far down each pixel is, `(h, w)`, and how far down the ground is over it, in full-size pixels."""
    y = np.arange(sheet.h, dtype=np.float32)[:, None] / sheet.scale
    across = np.arange(sheet.w) / sheet.scale - drawn.left
    ground = np.interp(across, np.arange(len(drawn.land)), drawn.land).astype(np.float32)
    return np.broadcast_to(y, (sheet.h, sheet.w)), ground
