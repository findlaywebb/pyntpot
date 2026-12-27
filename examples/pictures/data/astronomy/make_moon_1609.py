"""Rebuild `moon-1609.npz`: the Moon's face on the evening of 4 December 1609, and finer relief where its light ends.

It fetches nothing: give it the folder that holds `ldem_16_uint.tif` and the one that holds Horizons' `moon1609.txt`.
"""

import argparse
from pathlib import Path

import numpy as np
from PIL import Image

#: The hour drawn.
HOUR = "1609-Dec-04 17:00"
#: Where each number stands in a row of Horizons' answer.
COLUMNS = {
    "illuminated_percent": 5,
    "diameter_arcsec": 6,
    "observer_longitude_deg": 7,
    "observer_latitude_deg": 8,
    "sun_longitude_deg": 9,
    "sun_latitude_deg": 10,
    "pole_angle_deg": 11,
    "height_deg": 4,
    "azimuth_deg": 3,
}
#: The strip of relief: its west and east edges in degrees, and cells to a degree.
WEST, EAST, CELLS = -26, 34, 8
#: The step the heights are rounded to, in metres; and the kit's own count, from 10 km below the sphere.
STEP_M, COUNT_M, FLOOR_M = 20, 0.5, -10_000.0


def strip(path: Path) -> np.ndarray:
    """Heights in metres, north first, between the two longitudes."""
    whole = Image.open(path)
    a_degree = whole.width // 360
    edges = [(180 + side) * a_degree for side in (WEST, EAST)]
    counts = np.asarray(whole.crop((edges[0], 0, edges[1], whole.height)), np.float32)
    size = ((EAST - WEST) * CELLS, 180 * CELLS)
    high = Image.fromarray(counts * COUNT_M + FLOOR_M).resize(size, Image.Resampling.BOX)
    return ((np.asarray(high) / STEP_M).round() * STEP_M).astype(np.int16)


def main() -> None:
    """Write `moon-1609.npz` beside this script."""
    ask = argparse.ArgumentParser(description=__doc__)
    ask.add_argument("relief", type=Path, help="the folder of the relief map")
    ask.add_argument("ephemeris", type=Path, help="the folder of Horizons' answer")
    given = ask.parse_args()
    Image.MAX_IMAGE_PIXELS = None
    row = next(
        line for line in (given.ephemeris / "moon1609.txt").read_text().splitlines() if HOUR in line
    )
    cells = [cell.strip() for cell in row.split(",")]
    numbers = {name: float(cells[column]) for name, column in COLUMNS.items()}
    # A longitude is told from -180 to 180, east positive.
    for name in ("observer_longitude_deg", "sun_longitude_deg"):
        numbers[name] = (numbers[name] + 180) % 360 - 180
    np.savez_compressed(
        Path(__file__).parent / "moon-1609.npz",
        allow_pickle=False,
        height_m=strip(given.relief / "ldem_16_uint.tif"),
        west_east_deg=np.array([WEST, EAST], np.float32),
        hour=np.array(HOUR),
        **{name: np.array(value) for name, value in numbers.items()},
    )


if __name__ == "__main__":
    main()
