"""The lines on the map of the Moon's shadow: each road's ruling, the oval, the minutes, the coast and its water.

`ruled_along` gives lines that follow a road, evenly apart; `minutes` the middle of the road
of 1715 and a mark across it for every minute; `shallows` level lines on the water along the shores.

Places on the page are full-size pixels, y down. It is a helper, not a picture.
"""

import functools
from collections.abc import Sequence

import numpy as np
from eclipse_paths import CHANNEL, NORTH, Track, coast, hour_at, islands, tracks
from history_kit import runs_outside
from shadow_words import MAP, clearing

from pyntpot.ink import edge_distance, filled, resized
from pyntpot.letters import Setting

#: The picture's width and height in pixels.
SIZE = (3460, 3860)
#: How far apart the level lines along a shore are, the shortest worth a stroke, and how far out they reach.
_LINES_PX, _SHORT_PX, _REACH = 7.0, 5.0, (8.0, 26.0)
#: The longest line of the coast that is left out, in pixels round it: rocks too small for the pen.
_SPECK_PX = 26.0
#: Under this share of land a pixel is water, and of a shape a pixel is outside it.
_HALF = 0.5
#: The shortest piece worth drawing of a coast or a ruling that is broken off, in pixels.
_SCRAP_PX = 14.0
#: How near its two ends are when a shore closes on itself, in pixels.
_SHUT_PX = 3.0
#: The year of the road that leads.
FIRST = 1715


def track_of(year: int) -> Track:
    """One year's road."""
    return next(track for track in tracks() if track.year == year)


def on_map(places: np.ndarray) -> np.ndarray:
    """Longitudes and latitudes as places on the page."""
    return MAP.at(places[:, 0], places[:, 1])


def _inside(ring: np.ndarray | None = None) -> np.ndarray:
    """Which pixels are on the map, and inside a shape on it."""
    left, top, right, bottom = MAP.box
    box = np.array([(left, top), (right, top), (right, bottom), (left, bottom)])
    on = filled([box], w=SIZE[0], h=SIZE[1]) > _HALF
    return on if ring is None else on & (filled([ring], w=SIZE[0], h=SIZE[1]) > _HALF)


def kept(lines: Sequence[np.ndarray], on: np.ndarray) -> list[np.ndarray]:
    """The pieces of some lines that lie where `on` holds."""

    def off(x: np.ndarray, y: np.ndarray) -> np.ndarray:
        column, row = (
            np.clip(at, 0, n - 1).astype(int) for at, n in zip((x, y), SIZE, strict=True)
        )
        return ~on[row, column]

    pieces = [piece for line in lines for piece in runs_outside(line, off)]
    return [piece for piece in pieces if np.ptp(piece, axis=0).max() > _SCRAP_PX]


def road(track: Track) -> np.ndarray:
    """A road's outline on the page, cut to the map."""
    outline = on_map(track.outline)
    left, top, right, bottom = MAP.box
    return np.clip(outline, (left, top), (right, bottom))


def ruled_along(track: Track, apart: float) -> list[np.ndarray]:
    """Lines that go the way a road goes, from side to side of it and about so many pixels apart, cut to the map."""
    low, high = (on_map(np.stack([track.lon, side], 1)) for side in (track.low, track.high))
    slope = np.gradient(low[:, 1], low[:, 0]).mean()
    wide = np.abs(low - high)[:, 1].mean() / np.hypot(1, slope)
    count = max(round(wide / apart), 1)
    return kept([low + n / count * (high - low) for n in range(1, count)], _inside())


def sides(track: Track) -> list[np.ndarray]:
    """The two edges of a road, cut to the map."""
    low, high = (on_map(np.stack([track.lon, side], 1)) for side in (track.low, track.high))
    return kept([low, high], _inside())


def across(ring: np.ndarray, way_deg: float, apart: float) -> list[np.ndarray]:
    """Straight lines over a shape on the page, at an angle, so far apart."""
    middle, far = ring.mean(0), np.ptp(ring, axis=0).max()
    way = np.array([np.cos(np.radians(way_deg)), np.sin(np.radians(way_deg))])
    side = np.array([-way[1], way[0]])
    lines = [
        middle + side * off + way * np.array([[-far], [far]]) for off in np.arange(-far, far, apart)
    ]
    return kept(lines, _inside(ring))


@functools.cache
def minutes() -> tuple[np.ndarray, list[tuple[int, np.ndarray, np.ndarray]]]:
    """The middle of the road of 1715, and each minute after nine by Greenwich: its number, its place, and the way on."""
    track = track_of(FIRST)
    line = np.stack([track.lon, (track.low + track.high) / 2], 1)
    hours, middle = hour_at(FIRST, *line.T), on_map(line)
    left, top, right, bottom = MAP.box
    found = []
    for minute in range(-3, 17):
        hour = 9 + minute / 60
        near = np.array([hour - 0.01, hour, hour + 0.01])
        before, at, after = np.stack([np.interp(near, hours, middle[:, n]) for n in (0, 1)], 1)
        on = left < at[0] < right and top < at[1] < bottom
        if on and near[-1] < hours[-1]:
            found.append((minute, at, (after - before) / np.hypot(*(after - before))))
    return middle, found


def _rounded(line: np.ndarray) -> np.ndarray:
    """A coast on the page with its corners cut twice, as a burin turns them: it was measured point by point."""
    for _ in range(2):
        near = 0.75 * line[:-1] + 0.25 * line[1:]
        far = 0.25 * line[:-1] + 0.75 * line[1:]
        cut = np.stack([near, far], 1).reshape(-1, 2)
        shut = np.hypot(*(line[0] - line[-1])) < _SHUT_PX
        line = (
            np.concatenate([cut, cut[:1]]) if shut else np.concatenate([line[:1], cut, line[-1:]])
        )
    return line


def shores() -> list[np.ndarray]:
    """The coast on the page, without the smallest rocks."""
    lines = [on_map(line) for line in coast()]
    return [_rounded(line) for line in lines if np.ptp(line, axis=0).sum() > _SPECK_PX]


def ours() -> list[np.ndarray]:
    """The islands of Britain and Ireland on the page: all but the Channel Islands, and the Faroes north of the map."""
    rings = [
        on_map(line)
        for line in islands()
        if line[:, 1].mean() < NORTH
        and not (line[:, 0].mean() > CHANNEL[0] and line[:, 1].mean() < CHANNEL[1])
    ]
    return [_rounded(ring) for ring in rings if np.ptp(ring, axis=0).sum() > _SPECK_PX]


def _dry() -> np.ndarray:
    """The land at half the page's size, the Continent run off the page to the south-east."""
    shapes = []
    for line in shores():
        shut = np.hypot(*(line[0] - line[-1])) < _SHUT_PX
        far = np.array([(SIZE[0], line[-1, 1]), (SIZE[0], SIZE[1]), (line[0, 0], SIZE[1])])
        if shut or len(line) > 100:  # noqa: PLR2004 - a mainland, not a scrap of one
            shapes.append((line if shut else np.concatenate([line, far])) / 2)
    return filled(shapes, w=SIZE[0] // 2, h=SIZE[1] // 2)


def shallows(seed: int) -> list[np.ndarray]:
    """Level lines on the water, close along every shore, some long and some short."""
    dry = _dry()
    h, w = dry.shape
    off = np.abs(edge_distance(dry)) * 2
    rng = np.random.default_rng(seed)
    left, top, right, bottom = MAP.box
    rows = np.arange(top + 4, bottom - 4, _LINES_PX)
    slow = resized(rng.random((h // 24, w // 24)).astype(np.float32), w=w, h=h)
    reach = _REACH[0] + np.clip(slow, 0, 1) * (_REACH[1] - _REACH[0])
    lines = []
    for y in rows + rng.normal(0, 0.5, len(rows)):
        row = min(int(y / 2), h - 1)
        near = (dry[row] < _HALF) & (off[row] < reach[row] * rng.uniform(0.75, 1.25))
        near[: int(left / 2) + 1] = near[int(right / 2) - 1 :] = False
        ends = np.flatnonzero(np.diff(near.astype(int))) * 2.0 + 1
        for start, end in ends.reshape(-1, 2) + rng.normal(0, 1.1, (len(ends) // 2, 2)):
            if end - start > _SHORT_PX:
                lines.append(np.array([(start, y), (end, y + rng.normal(0, 0.4))]))
    return lines


def clear_of(lines: Sequence[np.ndarray], words: Sequence[Setting]) -> list[np.ndarray]:
    """The pieces of a coast, its water or a road's edge on the map that no word stands on."""
    covered = filled([clearing(word) for word in words], w=SIZE[0], h=SIZE[1]) > 0
    on = _inside() & ~covered

    def hidden(x: np.ndarray, y: np.ndarray) -> np.ndarray:
        column, row = (
            np.clip(at, 0, n - 1).astype(int) for at, n in zip((x, y), SIZE, strict=True)
        )
        return ~on[row, column]

    cut = [runs_outside(line, hidden) for line in lines]
    return [
        piece
        for pieces in cut
        for piece in pieces
        if len(pieces) == 1 or np.ptp(piece, axis=0).max() > _SCRAP_PX
    ]
