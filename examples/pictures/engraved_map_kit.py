"""What the engraved maps share: a line cut as a graver cuts it.

Key name: `swelled`, which gives lines the widths that `charts.Inked` and `ink_lines` take. It draws nothing and knows no map.
"""

import numpy as np
from history_kit import even, slow

#: How far apart the points of a cut line are, over how far a turn is felt, and how far the slow swelling of a long run is from
#: one swell to the next, in pixels.
_STEP, _FELT, _SWELL = 4.0, 44.0, 260.0
#: The width on a straight run, and in the sharpest turn, as shares of the pen; and how sharp that is, in degrees over `_FELT`.
_FULL, _FINE, _SHARP = 1.30, 0.42, 34.0
#: How long a cut is before the graver is lifted, the least and the most, in pixels; how far the next one starts before the last one
#: ends, and how far to the side of it.
_CUT, _LAPS, _ASIDE = (380.0, 1000.0), 18.0, 1.1
#: How far a cut takes to fill and to run out, in pixels, and how wide it is at either end.
_IN, _OUT, _POINT = 60.0, 130.0, 0.16


def swelled(lines: list[np.ndarray], *, seed: int) -> tuple[list[np.ndarray], list[np.ndarray]]:
    """Lines as a burin cuts them: full on a long run, fine into a turn, and now and then lifted and set in again.

    The widths are shares of the pen's own. A line comes back as several cuts, the next beginning beside the end of the last.
    """
    rng = np.random.default_rng(seed)
    cuts, widths = [], []
    for line in lines:
        fine = even(np.asarray(line, float), _STEP)
        wide = _FULL - (_FULL - _FINE) * _turning(fine)
        wide = wide * (1 + 0.20 * slow(rng, len(fine), _SWELL / _STEP))
        across = np.gradient(fine, axis=0)
        across = np.stack([-across[:, 1], across[:, 0]], 1) / np.hypot(*across.T)[:, None]
        first = 0
        while first < len(fine) - 1:
            last = first + round(rng.uniform(*_CUT) / _STEP)
            if len(fine) - last < _CUT[0] / 2 / _STEP:
                last = len(fine)
            own = slice(first, last)
            cut = fine[own] + across[own] * _ASIDE * rng.uniform(-1, 1)
            along = np.arange(len(cut)) * _STEP
            ends = np.minimum(along / _IN, (along[-1] - along) / _OUT)
            cuts.append(cut)
            widths.append(wide[own] * (_POINT + (1 - _POINT) * np.clip(ends, 0, 1) ** 0.75))
            first = len(fine) if last >= len(fine) else last - round(_LAPS / _STEP)
    return cuts, widths


def _turning(line: np.ndarray) -> np.ndarray:
    """How sharply a line of even points turns about each of them, 0 to 1."""
    n = round(_FELT / 2 / _STEP)
    padded = np.concatenate([np.repeat(line[:1], n, 0), line, np.repeat(line[-1:], n, 0)])
    before, after = line - padded[: -2 * n], padded[2 * n :] - line
    turn = np.arctan2(
        before[:, 0] * after[:, 1] - before[:, 1] * after[:, 0], (before * after).sum(axis=1)
    )
    sharp = np.clip(np.abs(np.degrees(turn)) / _SHARP, 0, 1)
    even_it = np.hanning(2 * n + 3)
    return np.convolve(np.pad(sharp, n + 1, mode="edge"), even_it / even_it.sum(), "valid")
