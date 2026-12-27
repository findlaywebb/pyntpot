"""Mars as it stood on one night of 1877: where each place on it was on the disc, and how bright the ground there is.

`Look` is the planet as a telescope showed it, south at the top, and `Chart` is the whole of it unrolled the same
way up. `places` tells the longitude and the latitude under each pixel of either, and `on_page` the pixel over a
place. `Ground` is the measured brightness of the ground, with the detail an eye at a small telescope would
not have held taken out. `Patch` is a part of the sheet with the disc or the map on it, ready to be painted.
Longitudes are west and in degrees, as the astronomers of the time counted them.

It is a helper, not a picture, and it lays no paint.
"""

import dataclasses
from pathlib import Path

import numpy as np
from moon_kit import sampled
from painting_kit import Page

from pyntpot.ink import Sheet, blurred, misfit, ramp

DATA = Path(__file__).resolve().parent / "data" / "astronomy" / "mars.npz"
#: The survey's cells to a degree, and the units of its brightness.
CELLS, ALBEDO_UNITS = 4, 500
#: How far the survey is blurred, in degrees: about what a glass of 13 inches would tell apart on a good night.
HELD = 2.3
#: South of this latitude the survey has ice in it.
ICE = -70
#: Room left round the disc and the map for the paint to stray into, in pixels.
ROOM = 50


@dataclasses.dataclass(frozen=True)
class Look:
    """The planet at one hour, and where its disc is on the sheet.

    `earth` and `sun` are the places on it with the Earth and the Sun overhead, west longitude and latitude. `pole`
    is how far its north pole leans from the sky's north, toward the east.
    """

    middle: tuple[float, float]
    radius: float
    earth: tuple[float, float]
    sun: tuple[float, float]
    pole: float

    @property
    def degree(self) -> float:
        """How many pixels a degree of the planet is at the middle of the disc."""
        return float(np.radians(self.radius))

    def _axes(self) -> tuple[np.ndarray, np.ndarray]:
        """The planet's north and its east on the sheet, right and down: the sky turned upside down."""
        lean = np.radians(self.pole)
        north = np.array([np.sin(lean), np.cos(lean)])
        return north, np.array([-north[1], north[0]])

    def places(self, x: np.ndarray, y: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """The west longitude and the latitude under each pixel, and the sine of the Sun's height there; off the disc, the limb's."""
        north, east = self._axes()
        right, down = (x - self.middle[0]) / self.radius, (y - self.middle[1]) / self.radius
        out = np.maximum(np.hypot(right, down), 1)
        right, down = right / out, down / out
        up = right * north[0] + down * north[1]
        aside = right * east[0] + down * east[1]
        near = np.sqrt(np.clip(1 - right**2 - down**2, 0, 1))
        tip = np.radians(self.earth[1])
        latitude = np.arcsin(np.clip(near * np.sin(tip) + up * np.cos(tip), -1, 1))
        west = self.earth[0] - np.degrees(np.arctan2(aside, near * np.cos(tip) - up * np.sin(tip)))
        noon = np.radians(self.sun[1])
        light = np.sin(latitude) * np.sin(noon) + np.cos(latitude) * np.cos(noon) * np.cos(
            np.radians(west - self.sun[0])
        )
        return west % 360, np.degrees(latitude), light

    def on_page(self, west: np.ndarray | float, latitude: np.ndarray | float) -> np.ndarray:
        """Where places on the planet are on the sheet, `(n, 2)`, though they be on the far side."""
        north, east = self._axes()
        lat, tip = np.radians(latitude), np.radians(self.earth[1])
        round_ = np.radians(self.earth[0] - np.asarray(west))
        aside = np.cos(lat) * np.sin(round_)
        up = np.cos(tip) * np.sin(lat) - np.sin(tip) * np.cos(lat) * np.cos(round_)
        return np.asarray(self.middle) + self.radius * (
            np.multiply.outer(aside, east) + np.multiply.outer(up, north)
        )

    def shows(self, west: np.ndarray, latitude: np.ndarray) -> bool:
        """Whether a line on the planet is wholly on this side of it, and clear of the limb."""
        lat, tip = np.radians(latitude), np.radians(self.earth[1])
        height = np.sin(lat) * np.sin(tip) + np.cos(lat) * np.cos(tip) * np.cos(
            np.radians(west - self.earth[0])
        )
        return bool(height.min() > 0.2)  # noqa: PLR2004 (some 12 degrees in from the limb)


@dataclasses.dataclass(frozen=True)
class Ground:
    """The brightness of the ground, from the survey: rows from the north, columns from 180 degrees by east."""

    albedo: np.ndarray

    @classmethod
    def read(cls) -> "Ground":
        """Read the survey and take out what the eye would lose."""
        albedo = np.load(DATA)["albedo"].astype(np.float32) / ALBEDO_UNITS
        # The survey's brightest ground in the far south is ice, and the picture has a cap of its own.
        ice = round((90 - ICE) * CELLS)
        albedo[ice:] = albedo[ice - 1].mean()
        room = 60
        wide = np.pad(albedo, ((0, 0), (room, room)), mode="wrap")
        return cls(blurred(wide, HELD * CELLS)[:, room:-room])

    def at(self, west: np.ndarray, latitude: np.ndarray) -> np.ndarray:
        """The brightness at each place, 0.1 for the darkest seas to 0.3 for the brightest deserts."""
        column = ((180 - west) % 360) * CELLS - 0.5
        return sampled(self.albedo, column, (90 - latitude) * CELLS - 0.5)


@dataclasses.dataclass(frozen=True)
class Chart:
    """A strip of the planet unrolled, south at the top: its corner on the sheet, the place there, and its pixels to a degree."""

    corner: tuple[float, float]
    west: float
    south: float
    north: float
    degree: float

    @property
    def breadth(self) -> float:
        """How broad it is, once round the planet."""
        return 360 * self.degree

    @property
    def height(self) -> float:
        """How tall it is."""
        return (self.north - self.south) * self.degree

    def places(self, x: np.ndarray, y: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """The west longitude and the latitude under each pixel; past the strip's ends the planet goes on round."""
        west = self.west + (x - self.corner[0]) / self.degree
        latitude = self.south + (y - self.corner[1]) / self.degree
        return west % 360, np.clip(latitude, -89, 89)

    def on_page(self, west: np.ndarray | float, latitude: np.ndarray | float) -> np.ndarray:
        """Where places are on the sheet, `(n, 2)`."""
        along = (np.asarray(west) - self.west) % 360
        down = np.asarray(latitude) - self.south
        return np.asarray(self.corner) + self.degree * np.stack([along, down], axis=-1)

    def shows(self, west: np.ndarray, latitude: np.ndarray) -> bool:
        """Whether a line on the planet is wholly on the strip, and not cut in two by its ends."""
        along = (west - self.west) % 360
        return bool(
            np.ptp(along) < 180  # noqa: PLR2004 (half the planet)
            and latitude.min() > self.south + 2
            and latitude.max() < self.north - 2
        )


@dataclasses.dataclass(frozen=True)
class Patch:
    """A part of the sheet with Mars on it, and a sheet of its own to paint it on.

    `left` and `top` are its corner in full-size pixels. For each pixel, `albedo` is how bright the ground is, `cover`
    whether there is any, `belts` a streak along the parallels as a hand leaves one, `edge` how far in from the limb or the
    map's frame it is, in pixels, and `light` the sine of the Sun's height, which on the map is 1.
    """

    sheet: Sheet
    seed: int
    left: float
    top: float
    albedo: np.ndarray
    cover: np.ndarray
    belts: np.ndarray
    edge: np.ndarray
    light: np.ndarray

    @classmethod
    def of_disc(cls, look: Look, ground: Ground, scale: float, *, seed: int) -> "Patch":
        """The planet as it was seen."""
        (cx, cy), side = look.middle, look.radius + ROOM
        sheet, x, y = _grid((cx - side, cy - side, 2 * side, 2 * side), scale, seed + 1)
        edge = look.radius - np.hypot(x - cx, y - cy)
        aside, down = _strayed(sheet, 30, (seed, 5, 1))
        west, latitude, light = look.places(x + aside, y + down)
        cover = misfit(ramp(edge, -1, 1), miss_px=2.5, scale=scale, seed=1)
        belts = _streaks(west, latitude, (seed, 4, 1))
        return cls(
            sheet, seed, cx - side, cy - side, ground.at(west, latitude), cover, belts, edge, light
        )

    @classmethod
    def of_chart(cls, chart: Chart, ground: Ground, scale: float, *, seed: int) -> "Patch":
        """The map, up to its frame and here and there a little short of it."""
        left, top = chart.corner[0] - ROOM, chart.corner[1] - ROOM
        wide, tall = chart.breadth + 2 * ROOM, chart.height + 2 * ROOM
        sheet, x, y = _grid((left, top, wide, tall), scale, seed + 2)
        aside, down = _strayed(sheet, 20, (seed, 5, 2))
        west, latitude = chart.places(x + aside, y + down)
        across = np.minimum(x - left, left + wide - x)
        edge = np.minimum(across, np.minimum(y - top, top + tall - y)) - ROOM
        cover = misfit(ramp(edge, -1, 1), miss_px=4, scale=scale, seed=2)
        belts = _streaks(west, latitude, (seed, 4, 2))
        return cls(
            sheet,
            seed,
            left,
            top,
            ground.at(west, latitude),
            cover,
            belts,
            edge,
            np.ones_like(edge),
        )

    def on(self, page: Page, field: np.ndarray) -> np.ndarray:
        """A field of the patch set in a field of the page, zero round it."""
        h, w = field.shape
        whole = np.zeros((page.sheet.h, page.sheet.w), np.float32)
        y, x = (round(at * page.sheet.scale) for at in (self.top, self.left))
        whole[y : y + h, x : x + w] = field
        return whole

    def hand(self, cell: float, *key: int) -> np.ndarray:
        """How a hand strays over the patch, about -0.5 to 0.5, in lumps `cell` pixels across."""
        return self.sheet.noise(cell, 3, np.random.default_rng([self.seed, *key])) - 0.5


def _grid(box: tuple[float, ...], scale: float, seed: int) -> tuple[Sheet, np.ndarray, np.ndarray]:
    """A sheet for a part of the page, left, top, breadth and height, and the full-size x and y of its pixels."""
    left, top, wide, tall = box
    y, x = np.mgrid[0 : round(tall * scale), 0 : round(wide * scale)].astype(np.float32) / scale
    sheet = Sheet(w=x.shape[1], h=x.shape[0], gran_px=4.0, seed=seed, scale=scale, damp=0.6)
    return sheet, x + left, y + top


def _streaks(west: np.ndarray, latitude: np.ndarray, key: tuple[int, ...]) -> np.ndarray:
    """Long uneven streaks that follow the parallels, about -1 to 1."""
    lots = np.random.default_rng(key).normal(0, 0.6, (120, 30)).astype(np.float32)
    lots[:, -1] = lots[:, 0]
    return sampled(lots, (west % 360) / 360 * 29, (latitude + 90) / 180 * 119)


def _strayed(sheet: Sheet, far: float, key: tuple[int, ...]) -> list[np.ndarray]:
    """How far to the side and down a hand that copies by eye puts each place, in pixels."""
    return [far * (sheet.noise(90, 3, np.random.default_rng([*key, n])) - 0.5) for n in range(2)]
