"""Rebuild `eclipses.npz`: where total eclipses of the Sun cross the British Isles, 1700 to 2100.

It fetches nothing: give it the folder that holds NASA's table of Besselian elements. The paths
are worked out here from the elements.
"""

import argparse
import csv
from pathlib import Path

import numpy as np

#: The first and last year of the eclipses looked at.
YEARS = (1700, 2100)
#: The box looked in: south, west, north, east, and its cells a degree.
BOX, CELLS = (49.0, -11.0, 61.0, 2.5), 20
#: The Earth's polar radius over its equatorial radius.
FLAT = 0.99664719
#: Degrees the Earth turns in a second of the difference between its clocks.
TURN = 0.00417807
#: How finely the shadow is followed, in hours: 2 seconds. At 30 the shadow of 1927, which was narrow and quick, was a row of
#: separate ovals with gaps between them.
STEP_H = 2 / 3600
#: The coarser grid and step that find which eclipses come near, and how near counts, in Earth radii.
COARSE_CELLS, COARSE_STEP_H, NEAR = 1, 2 / 60, 0.12


def element(row: dict[str, str], name: str, t: float) -> float:
    """One Besselian element `t` hours from the elements' epoch."""
    return sum(float(row[f"{name}{i}"]) * t**i for i in range(4) if f"{name}{i}" in row)


def shadow(
    row: dict[str, str], t: float, lat: np.ndarray, lon: np.ndarray
) -> tuple[np.ndarray, ...]:
    """Where each place stands from the shadow's axis at `t`: two offsets and its height above it."""
    reduced = np.arctan(FLAT * np.tan(np.radians(lat)))
    rs, rc = FLAT * np.sin(reduced), np.cos(reduced)
    dec = np.radians(element(row, "d", t))
    hour = np.radians(element(row, "mu", t) + lon - TURN * float(row["dt"]))
    xi = rc * np.sin(hour)
    eta = rs * np.cos(dec) - rc * np.cos(hour) * np.sin(dec)
    zeta = rs * np.sin(dec) + rc * np.cos(hour) * np.cos(dec)
    return element(row, "x", t) - xi, element(row, "y", t) - eta, zeta


def near(row: dict[str, str]) -> list[float]:
    """The times, if any, at which this eclipse's umbra comes close to the box."""
    lat, lon = grid(COARSE_CELLS)
    found = []
    for t in np.arange(float(row["tmin"]), float(row["tmax"]), COARSE_STEP_H):
        u, v, zeta = shadow(row, t, lat, lon)
        reach = np.abs(zeta * float(row["tan_f2"]) - element(row, "l2", t)) + NEAR
        if ((np.hypot(u, v) < reach) & (zeta > -NEAR)).any():
            found.append(float(t))
    return found


def grid(cells: int) -> tuple[np.ndarray, np.ndarray]:
    """The latitudes and longitudes of the middles of the box's cells, north first."""
    south, west, north, east = BOX
    lat = north - (np.arange(round((north - south) * cells)) + 0.5) / cells
    lon = west + (np.arange(round((east - west) * cells)) + 0.5) / cells
    grid_lon, grid_lat = np.meshgrid(lon, lat)
    return grid_lat, grid_lon


def totality(row: dict[str, str], times: list[float]) -> tuple[np.ndarray, np.ndarray]:
    """Seconds of totality and the Universal Time of its middle, in hours, at each place."""
    lat, lon = grid(CELLS)
    lasting = np.zeros(lat.shape)
    when = np.full(lat.shape, np.nan)
    best = np.full(lat.shape, np.inf)
    first, last = times[0] - COARSE_STEP_H, times[-1] + COARSE_STEP_H
    for t in np.arange(first, last, STEP_H):
        u, v, zeta = shadow(row, t, lat, lon)
        away = np.hypot(u, v)
        nearer = (away < best) & (zeta > 0)
        if not nearer.any():
            continue
        u1, v1, _ = shadow(row, t + STEP_H, lat, lon)
        speed = np.hypot(u1 - u, v1 - v) / STEP_H
        umbra = zeta * float(row["tan_f2"]) - element(row, "l2", t)
        half = np.sqrt(np.clip(umbra**2 - away**2, 0, None)) / speed * (umbra > 0)
        clock = (float(row["t0"]) + t - float(row["dt"]) / 3600) % 24
        best = np.where(nearer, away, best)
        lasting = np.where(nearer, 7200 * half, lasting)
        when = np.where(nearer, clock, when)
    return lasting, np.where(lasting > 0, when, np.nan)


def eclipses(source: Path) -> dict[str, np.ndarray]:
    """Every total eclipse of 1700 to 2100 whose totality touches the box."""
    with source.open(encoding="utf-8", newline="") as table:
        rows = [r for r in csv.DictReader(table) if YEARS[0] <= int(r["year"]) <= YEARS[1]]
    dates, seconds, clocks = [], [], []
    for row in rows:
        times = near(row) if row["eclipse_type"][0] in "TH" else []
        if not times:
            continue
        lasting, when = totality(row, times)
        if (lasting >= 1).any():
            dates.append(f"{int(row['year'])}-{int(row['month']):02d}-{int(row['day']):02d}")
            seconds.append(lasting.round().astype(np.int16))
            clocks.append(when.astype(np.float32))
    lat, lon = grid(CELLS)
    return {
        "date": np.array(dates),
        "totality_s": np.array(seconds),
        "middle_ut_h": np.array(clocks),
        "latitude": lat[:, 0].astype(np.float32),
        "longitude": lon[0].astype(np.float32),
    }


def main() -> None:
    """Write `eclipses.npz` beside this script from the folder of sources named."""
    ask = argparse.ArgumentParser(description=__doc__)
    ask.add_argument("sources", type=Path, help="the folder of downloaded sources")
    ask.add_argument("--out", type=Path, default=Path(__file__).parent, help="where to write")
    given = ask.parse_args()
    arrays = eclipses(given.sources / "besselian.csv")
    np.savez_compressed(given.out / "eclipses.npz", allow_pickle=False, **arrays)


if __name__ == "__main__":
    main()
