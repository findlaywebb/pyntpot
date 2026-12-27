"""An engraver's ornaments for a scheme of the heavens: shaded globes, a ringed one, rays, and a scrolled cartouche.

Key functions: `globe`, `ringed`, `open_ring`, `cross`, `rays`, `cartouche`. Each gives lines, `(n, 2)` full-size
pixels each, for one of a chart's pens.

It is a helper, not a picture. Nothing here carries a value but a globe's width and its place.
"""

import itertools
import math

import numpy as np

#: How far apart the lines that shade a globe are at its middle, in pixels.
SHADE_PX = 3.6
#: Half the width of the smallest globe whose shade is softened with pricks.
SOFTENED = 26.0
#: Half the width of a cartouche's shell, in pixels.
SHELL_PX = 74.0
#: A ring's width beside its globe's, outer edge and inner, and how far it is tipped towards us.
RING_OUT, RING_IN, TIPPED = 2.27, 1.45, 0.30


def _round(at: np.ndarray, half: float, first: float = 0.0, last: float = 360.0) -> np.ndarray:
    """A circle or a part of one, in degrees clockwise from three o'clock."""
    turn = np.radians(np.linspace(first, last, max(int(half * abs(last - first) / 170), 9)))
    return np.stack([np.cos(turn), np.sin(turn)], 1) * half + at


def globe(at: np.ndarray, half: float, light: float) -> list[np.ndarray]:
    """A ball's outline, and lines down its dark side that crowd to the edge.

    Args:
        at: Its middle.
        half: Half its width.
        light: Which way the light comes from, in degrees clockwise from three o'clock.
    """
    lines = [_round(at, half)]
    away = math.radians(light + 180)
    along, over = (
        np.array([math.cos(away), math.sin(away)]),
        np.array([-math.sin(away), math.cos(away)]),
    )
    count = max(int(half * 0.95 / SHADE_PX), 2)

    def down(bulge: float, reach: float) -> np.ndarray:
        turn = np.linspace(-reach, reach, max(int(half * reach), 7))
        return at + half * (bulge * np.cos(turn)[:, None] * along + np.sin(turn)[:, None] * over)

    for n in range(count):
        share = (n + 0.5) / count
        # The lines nearest the light are the shortest, so that the shade has a round edge and not a cut one.
        lines.append(
            down(math.sin(math.radians(4 + 78 * share)), math.radians(26 + 62 * share**0.6))
        )
    if half > SOFTENED:
        # Beyond the last line towards the light the burin only pricks the copper.
        for bulge, reach in ((-0.03, 34), (-0.13, 27), (-0.25, 18)):
            row = down(bulge, math.radians(reach))
            lines += [row[n : n + 3] for n in range(0, len(row) - 3, 7)]
    return lines


def ringed(at: np.ndarray, half: float, light: float, lean: float) -> list[np.ndarray]:
    """A globe with a ring round it, which passes before it and behind it.

    Args:
        at: Its middle.
        half: Half the globe's width.
        light: Which way the light comes from, as `globe` takes it.
        lean: How far the ring leans, in degrees clockwise.
    """
    turn = np.radians(np.linspace(0, 360, 181))
    c, s = math.cos(math.radians(lean)), math.sin(math.radians(lean))
    lines = []
    for wide in (RING_OUT, (RING_OUT + RING_IN) / 2 + 0.06, RING_IN):
        x, y = wide * half * np.cos(turn), wide * half * TIPPED * np.sin(turn)
        hidden = (y < 0) & (np.hypot(x, y) < half)
        ring = np.stack([x * c - y * s, x * s + y * c], 1) + at
        lines += _runs(ring, ~hidden)
    front = np.array([[c, s], [-s, c]])
    for line in globe(at, half, light):
        x, y = ((line - at) @ front.T).T
        wide = np.hypot(x / half, y / (half * TIPPED))
        lines += _runs(line, ~((y > 0) & (wide > RING_IN) & (wide < RING_OUT)))
    return lines


def _runs(line: np.ndarray, shown: np.ndarray) -> list[np.ndarray]:
    """The pieces of a line whose points are shown."""
    cuts = np.flatnonzero(np.diff(shown.astype(int))) + 1
    pieces = zip(np.split(line, cuts), np.split(shown, cuts), strict=True)
    return [piece for piece, seen in pieces if seen[0] and len(piece) > 1]


def open_ring(at: np.ndarray, half: float) -> list[np.ndarray]:
    """A planet nobody has measured: its outline broken into short strokes, with nothing in it."""
    count = max(round(2 * math.pi * half / 11), 6)
    each = 360 / count
    return [_round(at, half, n * each, (n + 0.62) * each) for n in range(count)]


def cross(at: np.ndarray, half: float) -> list[np.ndarray]:
    """A place with no size given: a small cross on its slant."""
    way = np.array([[1.0, 1.0], [1.0, -1.0]]) * half * 0.8
    return [np.array([at - w, at + w]) for w in way]


def rays(centre: np.ndarray, first: float, last: float, count: int) -> list[np.ndarray]:
    """A sun's rays between two circles, long and short by turns."""
    lines = []
    for n in range(count):
        turn = 2 * math.pi * (n + 0.5) / count
        way = np.array([math.sin(turn), -math.cos(turn)])
        end = last if n % 2 else first + 0.55 * (last - first)
        lines.append(np.array([centre + way * first, centre + way * end]))
    return lines


def _volute(at: np.ndarray, half: float, start: float, turns: float) -> np.ndarray:
    """A scroll that winds in from its outer end, from a way in degrees; minus turns wind the other way."""
    along = np.linspace(0, 1, 110)
    turn = np.radians(start + 360 * turns * along)
    out = half * (1 - 0.86 * along**0.85)
    return np.stack([np.cos(turn), np.sin(turn)], 1) * out[:, None] + at


def cartouche(box: tuple[float, float, float, float]) -> tuple[list[np.ndarray], list[np.ndarray]]:
    """A tablet with a double edge that rolls into a scroll at each corner, and a shell at its head.

    Args:
        box: The room for it, left, top, right and bottom.

    Returns:
        The outlines, and the finer lines that shade them.
    """
    left, top, right, bottom = box
    middle, roll = (left + right) / 2, 46.0
    edges, shade = [], []
    for side in (-1, 1):
        x = left + roll if side < 0 else right - roll
        for head in (-1, 1):
            y = top + roll if head < 0 else bottom - roll
            start = -90 * -head if head < 0 else 90
            at = np.array([x, y])
            edges.append(_volute(at, roll, start, -side * head * 1.6))
            edges.append(_volute(at, roll - 9, start, -side * head * 1.3))
        # The long side hollows in from one scroll to the other, and is shaded between its two edges.
        fall = np.linspace(0, 1, 64)
        hollow = np.sin(math.pi * fall)
        y = top + 1.6 * roll + (bottom - top - 3.2 * roll) * fall
        outer = np.stack([x + side * (roll * 0.72 - 16 * hollow), y], 1)
        inner = np.stack([x + side * (roll * 0.72 - 7 - 30 * hollow), y], 1)
        edges += [outer, inner]
        shade += [np.array([a, b]) for a, b in zip(outer[2:-3], inner[4:-1], strict=True)]
    shade += _shell(np.array([middle, top + 8]), SHELL_PX)
    for y, dip in ((top, 7.0), (top + 12, 6.0), (bottom, -7.0), (bottom - 12, -6.0)):
        along = np.linspace(0, 1, 120)
        x = left + roll + (right - left - 2 * roll) * along
        line = np.stack([x, y + dip * np.sin(math.pi * along)], 1)
        broken = (
            np.abs(x - middle) > SHELL_PX + 2 if y < (top + bottom) / 2 else np.ones(len(x), bool)
        )
        edges += _runs(line, broken)
    return edges, shade


def _shell(at: np.ndarray, half: float) -> list[np.ndarray]:
    """A scallop shell standing on a point: nine ribs, a scalloped lip and lines between the ribs."""
    lines = []
    ways = np.linspace(-172, -8, 10)
    for a, b in itertools.pairwise(ways):
        turn = np.radians(np.linspace(a, b, 14))
        lip = half * (1 + 0.10 * np.sin(np.linspace(0, math.pi, 14)))
        lines.append(np.stack([np.cos(turn), np.sin(turn)], 1) * lip[:, None] + at)
    for n, way in enumerate(np.linspace(-172, -8, 28)):
        turn = math.radians(way)
        step = np.array([math.cos(turn), math.sin(turn)])
        near, far = (0.12, 1.0) if n % 3 == 0 else (0.45, 0.93)
        lines.append(np.array([at + step * half * near, at + step * half * far]))
    return lines
