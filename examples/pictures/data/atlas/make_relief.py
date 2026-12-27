"""Make `relief-world.npz`, `relief-iceland.npz` and `relief-antarctica.npz`: the height of the land and the depth of the sea.

It takes files by hand, into one folder. From NOAA's ETOPO 2022: the whole world at 60 seconds, its surface saved as `surface.nc` and what
is under the ice as `bed.nc`, and the two tiles at 15 seconds that Iceland lies in, named by their north-west corners: `N75W030.nc` and
`N75W015.nc`. From Natural Earth: `ne_50m_antarctic_ice_shelves_polys.zip`, the ice that floats.

Run it with `uv run --with netcdf4 --with pyshp --with shapely python examples/pictures/data/atlas/make_relief.py FOLDER`.
"""

import argparse
from pathlib import Path

import netCDF4  # ty: ignore[import-not-found]
import numpy as np
import shapefile  # ty: ignore[import-not-found]
import shapely  # ty: ignore[import-not-found]
import shapely.geometry  # ty: ignore[import-not-found]

#: Cells to a degree in the grid of the world and in the tiles.
COARSE, FINE = 60, 240
#: The side of a tile in degrees.
TILE = 15
#: The west, south, east and north of Iceland's piece, in degrees, and its cells to a degree.
ICELAND, TO_A_DEGREE = (-25.5, 62.75, -12.5, 67.25), 120
#: The same of Antarctica's, and its cells in minutes, down and across: they are narrower towards the pole.
SOUTH, MINUTES = (-180, -90, 180, -60), (6, 15)


def averaged(cells: np.ndarray, by: int) -> np.ndarray:
    """The mean of each square of `by` cells."""
    rows, columns = cells.shape[0] // by, cells.shape[1] // by
    return cells[: rows * by, : columns * by].reshape(rows, by, columns, by).mean(axis=(1, 3))


def rounded(metres: np.ndarray, land: int, sea: int) -> np.ndarray:
    """Heights to the nearest step of so many metres, on land and in the sea, but never moved across the shore."""
    up = np.maximum(np.rint(metres / land) * land, 1)
    down = np.minimum(np.rint(metres / sea) * sea, -1)
    return np.where(metres > 0, up, down).astype(np.int16)


def band(path: Path, west: float, south: float, east: float, north: float) -> np.ndarray:
    """A piece of a grid of the whole world, the north first."""
    with netCDF4.Dataset(path) as book:
        rows = slice(round((south + 90) * COARSE), round((north + 90) * COARSE))
        columns = slice(round((west + 180) * COARSE), round((east + 180) * COARSE))
        return np.asarray(book["z"][rows, columns])[::-1]


def world(path: Path, by: int, land: int, sea: int) -> np.ndarray:
    """The whole world averaged over squares of `by` minutes, the north first, a strip at a time."""
    strips = [
        rounded(averaged(band(path, -180, top - 10, 180, top), by), land, sea)
        for top in range(90, -90, -10)
    ]
    return np.concatenate(strips)


def from_tiles(folder: Path, west: float, south: float, east: float, north: float) -> np.ndarray:
    """A piece put together from the 15-second tiles, the north first."""
    whole = np.full(
        (round((north - south) * FINE), round((east - west) * FINE)), np.nan, np.float32
    )
    for top in range(TILE * int(np.ceil(north / TILE)), TILE * int(np.floor(south / TILE)), -TILE):
        for left in range(TILE * int(np.floor(west / TILE)), int(np.ceil(east)), TILE):
            name = f"{'NS'[top < 0]}{abs(top):02d}{'EW'[left < 0]}{abs(left):03d}.nc"
            with netCDF4.Dataset(folder / name) as book:
                tile = np.asarray(book["z"])[::-1]
            down, along = round((top - north) * FINE), round((west - left) * FINE)
            from_row, from_column = max(down, 0), max(along, 0)
            part = tile[from_row : down + len(whole), from_column : along + whole.shape[1]]
            row, column = from_row - down, from_column - along
            whole[row : row + part.shape[0], column : column + part.shape[1]] = part
    if np.isnan(whole).any():
        raise ValueError("the tiles do not cover the piece")
    return whole


def antarctica(folder: Path) -> dict[str, np.ndarray]:
    """The top of the ice, the ground under it where it stands on ground, and where it floats. The sea is -1 deep."""
    (tall, wide), grids = MINUTES, []
    for name in ("surface.nc", "bed.nc"):
        cells = band(folder / name, *SOUTH)
        rows, columns = cells.shape[0] // tall, cells.shape[1] // wide
        grids.append(cells.reshape(rows, tall, columns, wide).mean(axis=(1, 3)))
    surface, bed = grids
    book = shapefile.Reader(str(folder / "ne_50m_antarctic_ice_shelves_polys.zip"))
    shapes = [
        shapely.make_valid(shapely.geometry.shape(s.__geo_interface__)) for s in book.shapes()
    ]
    floating = shapely.union_all(shapes)
    shapely.prepare(floating)
    west, south, east, north = SOUTH
    down, across = tall / COARSE, wide / COARSE
    lat, lng = np.mgrid[north - down / 2 : south : -down, west + across / 2 : east : across]
    shelf = shapely.contains_xy(floating, lng, lat)
    ground = np.where((surface > 0) & ~shelf, np.rint(bed / 20) * 20, 0).astype(np.int16)
    return {"height": np.maximum(rounded(surface, 5, 10), -1), "ground": ground, "shelf": shelf}


def write(path: Path, height: np.ndarray, box: tuple[float, ...], **more: np.ndarray) -> None:
    """Write a grid with the box it fills: west, south, east, north."""
    np.savez_compressed(path, allow_pickle=False, height=height, box=np.array(box, float), **more)


def main() -> None:
    """Write the files from the folder of grids named on the command line."""
    ask = argparse.ArgumentParser(description=__doc__)
    ask.add_argument("folder", type=Path, help="where the grid and the tiles are")
    ask.add_argument("--out", type=Path, default=Path(__file__).parent, help="where to write")
    given = ask.parse_args()
    height = world(given.folder / "surface.nc", 10, 20, 50)
    write(given.out / "relief-world.npz", height, (-180, -90, 180, 90))
    height = averaged(from_tiles(given.folder, *ICELAND), FINE // TO_A_DEGREE)
    write(given.out / "relief-iceland.npz", rounded(height, 5, 10), ICELAND)
    ice = antarctica(given.folder)
    write(given.out / "relief-antarctica.npz", ice.pop("height"), SOUTH, **ice)


if __name__ == "__main__":
    main()
