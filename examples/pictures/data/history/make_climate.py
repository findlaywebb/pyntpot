"""Rebuild `climate-grid.npz` from the NCEP/NCAR Reanalysis long-term monthly means.

It fetches nothing. Give it a folder holding `air.2m.mon.ltm.1991-2020.nc` and
`prate.sfc.mon.ltm.1991-2020.nc`. They are netCDF, which needs h5py:
`uv run --with h5py python examples/pictures/data/history/make_climate.py FOLDER`.
"""

import argparse
from pathlib import Path

import h5py  # ty: ignore[import-not-found]
import numpy as np

KELVIN = 273.15
#: Days in each month of an average year: a rate a second times these is millimetres a month.
DAYS = (31, 28.25, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31)


def field(path: Path, name: str) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Twelve months of one variable on longitudes from 180 west, with latitudes and longitudes."""
    with h5py.File(path, "r") as h:
        lat, lon = h["lat"][:], (h["lon"][:] + 180) % 360 - 180
        values = h[name][:]
    order = np.argsort(lon)
    return values[:, :, order].astype(np.float32), lat, lon[order]


def main() -> None:
    """Write `climate-grid.npz` from the folder of sources named on the command line."""
    ask = argparse.ArgumentParser(description=__doc__)
    ask.add_argument("sources", type=Path, help="the folder of downloaded sources")
    ask.add_argument("--out", type=Path, default=Path(__file__).parent, help="where to write")
    given = ask.parse_args()
    air, lat, lon = field(given.sources / "air.2m.mon.ltm.1991-2020.nc", "air")
    rate = field(given.sources / "prate.sfc.mon.ltm.1991-2020.nc", "prate")[0]
    rain = np.maximum(rate * 86400 * np.array(DAYS, np.float32)[:, None, None], 0)
    np.savez_compressed(
        given.out / "climate-grid.npz",
        allow_pickle=False,
        lat=lat.astype(np.float32),
        lon=lon.astype(np.float32),
        temperature=(air - KELVIN).round(1),
        rainfall=rain.round(0),
    )


if __name__ == "__main__":
    main()
