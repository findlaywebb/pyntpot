"""Make `rivers-iceland.npz`: nine great rivers of Iceland, each from the ice to the sea, worked out from the relief.

No surveyed rivers are in the public domain at this size, so these are traced down `relief-iceland.npz`, beside this file. Every hollow is
filled until it spills, and each cell drains to the lowest of the eight round it. A river is then the way down from the place in
`SPRINGS` where it leaves its glacier. In the southern lowland the ground is flatter than the relief is true, and there Þjórsá and
Hvítá were read by eye off NASA's Blue Marble at 500 metres, where both can be seen: `SEEN` is where they go, from the place where the
way down comes nearest to it.

Run it with `uv run python examples/pictures/data/atlas/make_rivers.py`. It takes about a minute.
"""

import argparse
import heapq
from pathlib import Path

import numpy as np

#: Where each river leaves the ice, or the lake below it: longitude and latitude.
SPRINGS = {
    "Þjórsá": (-18.60, 64.70),
    "Hvítá": (-19.85, 64.60),
    "Blanda": (-19.10, 64.93),
    "Skjálfandafljót": (-17.70, 64.72),
    "Jökulsá á Fjöllum": (-16.85, 64.88),
    "Lagarfljót": (-15.45, 64.82),
    "Skaftá": (-18.15, 64.17),
    "Skeiðará": (-17.15, 64.02),
    "Markarfljót": (-19.15, 63.75),
}
#: The lower courses of two of them, to the sea, as seen from space.
SEEN = {
    "Þjórsá": (
        *((-19.86, 64.10), (-20.06, 64.063), (-20.23, 64.016), (-20.34, 64.03), (-20.48, 64.013)),
        *((-20.52, 63.99), (-20.54, 63.953), (-20.67, 63.927), (-20.71, 63.887), (-20.69, 63.844)),
        (-20.80, 63.778),
    ),
    "Hvítá": (
        *((-20.28, 64.208), (-20.37, 64.152), (-20.48, 64.135), (-20.55, 64.102), (-20.60, 64.066)),
        *((-20.64, 64.026), (-20.70, 63.976), (-20.84, 64.0), (-20.95, 63.99), (-20.98, 63.943)),
        *((-21.12, 63.933), (-21.23, 63.93), (-21.21, 63.894)),
    ),
}
#: How far from a spring its river may be, in cells down and across.
NEAR = (5, 8)
#: How much each filled cell stands over the one it spills to, in metres, and a degree of latitude in kilometres.
SPILL, DEGREE_KM = 1e-3, 111.2
#: The eight cells round a cell.
ROUND = [(down, along) for down in (-1, 0, 1) for along in (-1, 0, 1) if down or along]


def as_seen(way: np.ndarray, course: np.ndarray) -> np.ndarray:
    """A way down to the place where it comes nearest to a course that was seen, and then that course.

    Both are longitude, latitude and, of the way, the square kilometres that drain through; the course is given those evenly.
    """
    corners = np.arange(len(course))
    steps = np.linspace(0, len(course) - 1, 8 * len(course))
    lng, lat = (np.interp(steps, corners, column) for column in course.T)
    apart = np.hypot((way[:, :1] - lng) * np.cos(np.radians(64)), way[:, 1:2] - lat)
    here, there = np.unravel_index(np.argmin(apart), apart.shape)
    drains = np.linspace(way[here, 2], way[-1, 2], len(lng) - there)
    return np.concatenate([way[:here], np.stack([lng[there:], lat[there:], drains], axis=1)])


def filled(height: np.ndarray) -> np.ndarray:
    """The ground with its hollows full, from the sea and the edge of the grid inward, lowest first."""
    h, w = height.shape
    out = height.astype(np.float64)
    seen = height <= 0
    seen[[0, -1]] = seen[:, [0, -1]] = True
    waiting = [(out[y, x], y, x) for y, x in np.argwhere(seen).tolist()]
    heapq.heapify(waiting)
    while waiting:
        level, y, x = heapq.heappop(waiting)
        for down, along in ROUND:
            i, j = y + down, x + along
            if 0 <= i < h and 0 <= j < w and not seen[i, j]:
                seen[i, j] = True
                out[i, j] = max(out[i, j], level + SPILL)
                heapq.heappush(waiting, (out[i, j], i, j))
    return out


def drained(level: np.ndarray, cell_km: tuple[float, float]) -> tuple[np.ndarray, np.ndarray]:
    """The cell that each drains to, as an index with -1 for none, and the square kilometres that drain through it."""
    h, w = level.shape
    steepest, to = np.zeros((h, w)), np.full((h, w), -1)
    index = np.arange(h * w).reshape(h, w)
    padded = np.pad(level, 1, constant_values=np.inf)
    padded_index = np.pad(index, 1, constant_values=-1)
    for down, along in ROUND:
        part = (slice(1 + down, h + 1 + down), slice(1 + along, w + 1 + along))
        fall = (level - padded[part]) / np.hypot(down * cell_km[0], along * cell_km[1])
        steeper = fall > steepest
        steepest = np.where(steeper, fall, steepest)
        to = np.where(steeper, padded_index[part], to)
    to = np.where(level > 0, to, -1).ravel()
    area = np.full(h * w, cell_km[0] * cell_km[1]) * (level.ravel() > 0)
    for cell in np.argsort(-level, axis=None).tolist():
        if to[cell] >= 0:
            area[to[cell]] += area[cell]
    return to, area


def main() -> None:
    """Write the rivers."""
    ask = argparse.ArgumentParser(description=__doc__)
    ask.add_argument("--out", type=Path, default=Path(__file__).parent, help="where to write")
    given = ask.parse_args()
    relief = np.load(Path(__file__).parent / "relief-iceland.npz")
    height, (west, south, east, north) = relief["height"], relief["box"]
    h, w = height.shape
    tall, wide = (north - south) / h, (east - west) / w
    cell_km = (tall * DEGREE_KM, wide * DEGREE_KM * np.cos(np.radians((north + south) / 2)))
    to, area = drained(filled(height), (float(cell_km[0]), float(cell_km[1])))
    rivers = []
    for name, (lng, lat) in SPRINGS.items():
        row, column = int((north - lat) / tall), int((lng - west) / wide)
        part = area.reshape(h, w)[
            row - NEAR[0] : row + NEAR[0] + 1, column - NEAR[1] : column + NEAR[1] + 1
        ]
        down, along = np.unravel_index(np.argmax(part), part.shape)
        cell = int((row - NEAR[0] + down) * w + column - NEAR[1] + along)
        line = [cell]
        while (cell := int(to[cell])) >= 0:
            line.append(cell)
        cells = np.array(line)
        places = west + (cells % w + 0.5) * wide, north - (cells // w + 0.5) * tall
        way = np.stack([*places, area[cells]], axis=1)
        rivers.append(as_seen(way, np.array(SEEN[name])) if name in SEEN else way)
    whole = np.concatenate(rivers)
    np.savez_compressed(
        given.out / "rivers-iceland.npz",
        allow_pickle=False,
        name=np.array(list(SPRINGS)),
        places=whole[:, :2].astype(np.float32),
        start=np.cumsum([0, *(len(line) for line in rivers)]).astype(np.int32),
        drains=np.rint(whole[:, 2]).astype(np.int32),
    )


if __name__ == "__main__":
    main()
