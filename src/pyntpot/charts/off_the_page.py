"""What a chart is asked to show where there is no paper.

Key function: `told_of_what_is_off`, which names in the log each word, shape and stripe that lies wholly off the page.

It refuses nothing and moves nothing: a picture may be cut off at its edge on purpose. What is half on the page is let by.
"""

import logging
from collections.abc import Sequence

import numpy as np

from pyntpot.charts.drawn import Drawn
from pyntpot.letters import Setting, measure_setting

log = logging.getLogger(__name__)


def told_of_what_is_off(drawn: Drawn, size: tuple[int, int]) -> None:
    """Warn of each thing a part wants drawn that no part of the page has.

    Args:
        drawn: What the part wants drawn, in full-size pixels.
        size: The page's width and height.
    """
    rings = [("shapes", each.colour, each.shapes) for each in drawn.colours]
    rings += [("stripes", each.colour, each.lines) for each in drawn.stripes]
    for kind, colour, lines in rings:
        off = sum(_off(line, size) for line in lines)
        if off:
            log.warning(
                "%d of %d %s in %s: off the page, and not seen", off, len(lines), kind, colour
            )
    for word in drawn.words:
        if _off(_extent(word), size):
            log.warning("%r: off the page, and not seen", word.text or " ".join(word.lines))


def _off(points: np.ndarray | Sequence[tuple[float, float]], size: tuple[int, int]) -> bool:
    """Whether the box round some points has no paper under it; not where there are none or one is missing."""
    given = np.asarray(points, np.float64).reshape(-1, 2)
    if not len(given):
        return False
    return bool((given.max(axis=0) < 0).any() or (given.min(axis=0) > size).any())


def _extent(word: Setting) -> np.ndarray:
    """Corners round a word, or its path with room for its letters on each side."""
    if word.anchor is None:
        path = np.asarray(word.path, np.float64)
        return np.concatenate([path - word.size, path + word.size])
    wide, tall = measure_setting(word)
    x, y = word.anchor
    left = x - wide * {"start": 0.0, "middle": 0.5, "end": 1.0}[word.align]
    return np.array([(left, y - word.size), (left + wide, y + tall)])
