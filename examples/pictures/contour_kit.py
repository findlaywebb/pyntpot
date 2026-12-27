"""Level lines of a gridded field, for the charts that need them: isobars, isotherms, a hill's contours.

`level_lines` traces where a field crosses a level, by marching squares, and joins the pieces into lines.

It is a helper, not a picture.
"""

import collections

import numpy as np

#: The four sides of a cell, each as the corner it starts from and the way it runs, as row and column.
_SIDES = (((0, 0), (0, 1)), ((0, 1), (1, 0)), ((1, 0), (0, 1)), ((0, 0), (1, 0)))

type _Key = tuple[int, int, int]


def level_lines(field: np.ndarray, level: float) -> list[np.ndarray]:
    """The lines along which a field, `(h, w)`, is at a level, each `(n, 2)` points of column and row."""
    above = field >= level
    cells = above[:-1, :-1] ^ above[:-1, 1:] | above[1:, :-1] ^ above[1:, 1:]
    cells |= above[:-1, :-1] ^ above[1:, :-1]
    links: dict[_Key, list[_Key]] = collections.defaultdict(list)
    places: dict[_Key, tuple[float, float]] = {}
    for r, c in np.argwhere(cells):
        found = []
        for (dr, dc), (ar, ac) in _SIDES:
            a, b = (int(r + dr), int(c + dc)), (int(r + dr + ar), int(c + dc + ac))
            if above[a] == above[b]:
                continue
            share = (level - field[a]) / (field[b] - field[a])
            key = (a[0], a[1], ac)
            places[key] = (a[1] + share * ac, a[0] + share * ar)
            found.append(key)
        for one, two in zip(found[::2], found[1::2], strict=False):
            links[one].append(two)
            links[two].append(one)
    return _joined(links, places)


def _joined(
    links: dict[_Key, list[_Key]], places: dict[_Key, tuple[float, float]]
) -> list[np.ndarray]:
    """The crossings walked from one to the next: the lines that end first, then the rings."""
    left = {key: list(near) for key, near in links.items()}
    out = []
    for start in sorted(left, key=lambda key: (len(links[key]), key)):
        if not left[start]:
            continue
        walk = [start]
        while left[walk[-1]]:
            here = walk[-1]
            onward = left[here].pop()
            left[onward].remove(here)
            walk.append(onward)
        out.append(np.array([places[key] for key in walk]))
    return out
