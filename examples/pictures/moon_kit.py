"""The Moon as it stood: its relief lit by the Sun of one hour, cast shadows and all, and seen from the Earth.

`Lit` holds, for each pixel of a disc, the light, the height of the sun, the brightness of the ground and where on
the Moon it is. `lit_moon` works it out from the relief, the albedo and the two points under the Earth
and the Sun. Angles are in degrees, east positive; heights are in metres over the 1,737.4 km sphere.

It is a helper, not a picture, and it lays no paint.
"""

import dataclasses
from pathlib import Path

import numpy as np
from PIL import Image

DATA = Path(__file__).resolve().parent / "data" / "astronomy"
#: The sphere the heights are told from, in metres.
SPHERE_M = 1_737_400.0
#: Half the Sun's breadth, seen from the Moon.
HALF_SUN = 0.267
#: Where a shadow is looked for: ground with the sun between these heights over its level horizon, and how far off,
#: in metres, step by step.
LOW_SUN = (-7.0, 24.0)
REACH_M = np.geomspace(3500, 420_000, 70)


@dataclasses.dataclass(frozen=True)
class Relief:
    """A map of heights: its rows from the north, its columns between two longitudes."""

    height: np.ndarray
    west: float
    east: float

    @property
    def cells(self) -> float:
        """Cells to a degree."""
        return float(self.height.shape[0]) / 180

    def at(
        self, longitude: np.ndarray, latitude: np.ndarray, field: np.ndarray | None = None
    ) -> np.ndarray:
        """The heights, or a field on the same grid, read between the cells."""
        grid = self.height if field is None else field
        return sampled(
            grid, (longitude - self.west) * self.cells - 0.5, (90 - latitude) * self.cells - 0.5
        )


@dataclasses.dataclass(frozen=True)
class Lit:
    """What each pixel of the disc shows; every field is 0 off it."""

    disc: np.ndarray
    light: np.ndarray
    sun_height: np.ndarray
    ground: np.ndarray
    longitude: np.ndarray
    latitude: np.ndarray
    facing: np.ndarray


def sampled(grid: np.ndarray, column: np.ndarray, row: np.ndarray) -> np.ndarray:
    """A grid read between its cells, its edges carried on."""
    h, w = grid.shape
    column, row = np.clip(column, 0, w - 1), np.clip(row, 0, h - 1)
    left, top = np.minimum(column.astype(int), w - 2), np.minimum(row.astype(int), h - 2)
    right, down = (column - left).astype(np.float32), (row - top).astype(np.float32)
    upper = grid[top, left] * (1 - right) + grid[top, left + 1] * right
    lower = grid[top + 1, left] * (1 - right) + grid[top + 1, left + 1] * right
    return upper * (1 - down) + lower * down


def direction(longitude: np.ndarray | float, latitude: np.ndarray | float) -> np.ndarray:
    """The unit vector of a place on the Moon, its axes last."""
    lon, lat = np.radians(longitude), np.radians(latitude)
    return np.stack(
        np.broadcast_arrays(np.cos(lat) * np.cos(lon), np.cos(lat) * np.sin(lon), np.sin(lat)), -1
    )


def light_on(
    relief: Relief, sun: tuple[float, float], coarse: Relief, steep: float = 1.0
) -> tuple[np.ndarray, np.ndarray]:
    """How much of the Sun each cell of a map gets, 0 to 1, and how squarely: shadows are looked for on `coarse` too.

    `steep` makes every slope that many times as steep for how squarely it takes the light, and never for a shadow.
    """
    h, w = relief.height.shape
    latitude = 90 - (np.arange(h) + 0.5) / relief.cells
    longitude = relief.west + (np.arange(w) + 0.5) / relief.cells
    lon, lat = np.meshgrid(longitude, latitude)
    up, towards = direction(lon, lat), direction(*sun)
    level = np.degrees(np.arcsin(np.clip(up @ towards, -1, 1)))
    # The slope of the ground: its rise to the east and the north, in metres a metre.
    a_cell = np.radians(1 / relief.cells) * SPHERE_M
    rise_n = -np.gradient(relief.height, a_cell, axis=0)
    rise_e = np.gradient(relief.height, a_cell, axis=1) / np.maximum(np.cos(np.radians(lat)), 0.05)
    east = np.stack([-np.sin(np.radians(lon)), np.cos(np.radians(lon)), np.zeros_like(lon)], -1)
    north = np.cross(up, east)
    normal = up - steep * (rise_e[..., None] * east + rise_n[..., None] * north)
    square = np.clip((normal @ towards) / np.linalg.norm(normal, axis=-1), 0, 1)
    lit = (level > 0).astype(np.float32)
    low = (level > LOW_SUN[0]) & (level < LOW_SUN[1])
    foot = up[low] * (SPHERE_M + relief.height[low])[:, None]
    # The least height, as an angle, by which the Sun's rays clear the ground on their way.
    clear = np.full(len(foot), 90.0)
    for away in REACH_M:
        ray = foot + away * towards
        far = np.linalg.norm(ray, axis=1)
        ray_lat, ray_lon = (
            np.degrees(np.arcsin(ray[:, 2] / far)),
            np.degrees(np.arctan2(ray[:, 1], ray[:, 0])),
        )
        inside = ray_lon < relief.east - 1
        ground = np.where(inside, relief.at(ray_lon, ray_lat), coarse.at(ray_lon, ray_lat))
        clear = np.minimum(clear, np.degrees((far - SPHERE_M - ground) / away))
    lit[low] = np.clip(clear / (2 * HALF_SUN) + 0.5, 0, 1)
    return lit, square.astype(np.float32)


def lit_moon(
    fine: Relief, *, earth: tuple[float, float], sun: tuple[float, float], lean: float,
    grid: tuple[np.ndarray, np.ndarray], steep: float = 1.0,
) -> Lit:  # fmt: skip
    """The disc, lit.

    `grid` is each pixel's place from the disc's middle in its radii, right and down; `lean` is how far the
    Moon's north leans to the right of the top of the page; `steep` is that of `light_on`.
    """
    across, down = grid
    turn = np.radians(lean)
    x = across * np.cos(turn) + down * np.sin(turn)
    y = across * np.sin(turn) - down * np.cos(turn)
    disc = x**2 + y**2 < 1
    z = np.sqrt(np.clip(1 - x**2 - y**2, 0, 1))
    b = np.radians(earth[1])
    south_north = y * np.cos(b) + z * np.sin(b)
    towards = z * np.cos(b) - y * np.sin(b)
    latitude = np.degrees(np.arcsin(np.clip(south_north, -1, 1)))
    longitude = (np.degrees(np.arctan2(x, towards)) + earth[0] + 180) % 360 - 180
    whole = np.load(DATA / "moon.npz")["height_m"].astype(np.float32)
    coarse = Relief(whole, -180.0, 180.0)
    shares = []
    in_strip = (longitude > fine.west + 0.5) & (longitude < fine.east - 0.5)
    far, near = light_on(coarse, sun, coarse, steep), light_on(fine, sun, coarse, steep)
    for broad, close in zip(far, near, strict=True):
        shares.append(
            np.where(
                in_strip, fine.at(longitude, latitude, close), coarse.at(longitude, latitude, broad)
            )
        )
    tone = np.asarray(Image.open(DATA / "moon-albedo.jpg"), np.float32) / 255
    ground = sampled(
        tone,
        (longitude + 180) * tone.shape[1] / 360 - 0.5,
        (90 - latitude) * tone.shape[0] / 180 - 0.5,
    )
    level = np.degrees(np.arcsin(np.clip(direction(longitude, latitude) @ direction(*sun), -1, 1)))
    # Light comes off the Moon's dust as Lommel and Seeliger had it: the limb is as bright as the middle.
    square = shares[1]
    light = shares[0] * square / (square + z + 0.05)
    fields = (light, level, ground, longitude, latitude, z)
    return Lit(disc, *(np.where(disc, field, 0).astype(np.float32) for field in fields))
