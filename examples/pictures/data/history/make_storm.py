"""Rebuild `royal-charter.npz` from the NOAA 20th Century Reanalysis, version 3.

It fetches nothing. Give it a folder holding the year files `prmsl.1859.nc`,
`uwnd.10m.1859.nc` and `vwnd.10m.1859.nc`. They are netCDF, which needs h5py:
`uv run --with h5py python examples/pictures/data/history/make_storm.py FOLDER`.
"""

import argparse
from pathlib import Path

import h5py  # ty: ignore[import-not-found]
import numpy as np

#: South, north, west and east of the box kept, in degrees.
SOUTH, NORTH, WEST, EAST = 40, 68, -30, 12
FIRST, LAST = np.datetime64("1859-10-25T00"), np.datetime64("1859-10-27T00")
#: Hours between the fields kept.
STEP = 6


def field(path: Path, name: str) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """One variable over the box and the days kept: values, times, latitudes and longitudes."""
    with h5py.File(path, "r") as h:
        hours = h["time"][:].astype(np.int64)
        time = np.datetime64("1800-01-01T00") + hours.astype("timedelta64[h]")
        lat, lon = h["lat"][:], (h["lon"][:] + 180) % 360 - 180
        keep = (time >= FIRST) & (time <= LAST)
        keep &= (hours - hours[0]) % STEP == 0
        rows = np.flatnonzero((lat >= SOUTH) & (lat <= NORTH))
        cols = np.flatnonzero((lon >= WEST) & (lon <= EAST))
        cols = cols[np.argsort(lon[cols])]
        values = np.stack([h[name][i][rows][:, cols] for i in np.flatnonzero(keep)])
    return values.astype(np.float32), time[keep], lat[rows], lon[cols]


def main() -> None:
    """Write `royal-charter.npz` from the folder of sources named on the command line."""
    ask = argparse.ArgumentParser(description=__doc__)
    ask.add_argument("sources", type=Path, help="the folder of downloaded sources")
    ask.add_argument("--out", type=Path, default=Path(__file__).parent, help="where to write")
    given = ask.parse_args()
    pressure, time, lat, lon = field(given.sources / "prmsl.1859.nc", "prmsl")
    wind = {n: field(given.sources / f"{n}.10m.1859.nc", n)[0] for n in ("uwnd", "vwnd")}
    np.savez_compressed(
        given.out / "royal-charter.npz",
        allow_pickle=False,
        time=time.astype(str),
        lat=lat.astype(np.float32),
        lon=lon.astype(np.float32),
        pressure=(pressure / 100).round(2),
        u=wind["uwnd"].round(2),
        v=wind["vwnd"].round(2),
    )


if __name__ == "__main__":
    main()
