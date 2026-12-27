"""What a chart is asked to show where there is no paper, or past the edge of its panel.

Key functions: `told_of_what_is_off`, which names in the log each word, shape and stripe that lies wholly off the page;
`told_of_what_is_cut`, which counts there what a part cut off at its panel's edge and has nothing left of.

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


def told_of_what_is_cut(part: str, what: str, gone: Sequence[int], of: int) -> None:
    """Warn that some of a part's things lie wholly off its panel: once, since a coast may have a thousand lines there.

    Args:
        part: The part's name.
        what: What one of them is, such as `"line"`.
        gone: The numbers of those with nothing on the panel.
        of: How many there are in all.
    """
    if gone:
        msg = "%s: %d of %d %ss are off the panel, and not drawn; the first is %s %d"
        log.warning(msg, part, len(gone), of, what, what, gone[0])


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
